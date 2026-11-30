"""Claude 호출 공통부. 구조화 출력(Pydantic)으로 받는다."""
from __future__ import annotations

import os
import threading
import time
from dataclasses import dataclass
from typing import TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class LLMUnavailable(RuntimeError):
    """키가 없거나 호출이 실패해 오프라인 규칙 모드로 내려가야 할 때."""


def llm_enabled() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def model_name() -> str:
    return os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-5")


def minor_model_name() -> str:
    """조연 인물(주 담당·피해 교원·학부모가 아닌 역할)의 행위자 모델. 짧은 행동 하나를 고르는 일이라 빠른 모델을 쓴다."""
    return os.environ.get("ANTHROPIC_MINOR_MODEL", "claude-haiku-5-5")


def _supports_fallback(model: str) -> bool:
    # Haiku는 서버 측 refusal fallback이 없다 (보내면 거절된다)
    return not model.startswith("claude-haiku")


_client = None
_client_lock = threading.Lock()


def _get_client():
    global _client
    with _client_lock:  # 두 구조를 동시에 돌릴 때 클라이언트를 한 번만 만든다
        if _client is None:
            import anthropic
            _client = anthropic.Anthropic()
    return _client


@dataclass
class CallStat:
    schema: str
    seconds: float
    model: str = ""
    input_tokens: int = 0
    cache_read: int = 0
    cache_write: int = 0
    output_tokens: int = 0


# 호출마다 걸린 시간과 캐시 적중을 모아 둔다 (화면에서 실행 속도를 보여 줄 때 쓴다)
STATS: list[CallStat] = []
_stats_lock = threading.Lock()


def reset_stats() -> None:
    with _stats_lock:
        STATS.clear()


def stats_summary() -> dict:
    with _stats_lock:
        xs = list(STATS)
    if not xs:
        return {}
    secs = sorted(x.seconds for x in xs)
    prompt = sum(x.input_tokens + x.cache_read + x.cache_write for x in xs)
    return {"호출 수": len(xs), "평균(초)": round(sum(secs) / len(secs), 2),
            "중앙값(초)": round(secs[len(secs) // 2], 2), "최대(초)": round(secs[-1], 2),
            "캐시 적중률": round(sum(x.cache_read for x in xs) / prompt, 3) if prompt else 0.0}


def _record(schema: str, seconds: float, usage, model: str = "") -> None:
    st = CallStat(schema, seconds, model)
    if usage is not None:
        st.input_tokens = usage.input_tokens or 0
        st.cache_read = getattr(usage, "cache_read_input_tokens", 0) or 0
        st.cache_write = getattr(usage, "cache_creation_input_tokens", 0) or 0
        st.output_tokens = usage.output_tokens or 0
    with _stats_lock:
        STATS.append(st)


def call_structured(system: str, user: str, schema: type[T], effort: str = "medium",
                    max_tokens: int = 8000, context: str = "", model: str | None = None) -> T:
    """context: 한 실행 안에서 바뀌지 않는 앞부분(조직 구조·사안 등). 주면 system과 함께 캐시한다.

    프롬프트 캐싱은 앞부분이 바이트 단위로 같아야 적중하므로, 매 호출 달라지는 내용(진행 기록·심사할 행동)은
    user에, 고정된 내용은 context에 넣는다.
    """
    if not llm_enabled():
        raise LLMUnavailable("ANTHROPIC_API_KEY 없음")
    import anthropic

    content = []
    if context:
        content.append({"type": "text", "text": context, "cache_control": {"type": "ephemeral"}})
    content.append({"type": "text", "text": user})
    model = model or model_name()
    extra = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"} if _supports_fallback(model) else {}
    t0 = time.perf_counter()
    try:
        resp = _get_client().beta.messages.parse(
            model=model,
            max_tokens=max_tokens,
            # system은 역할·심사관마다 고정이라 캐시 지점을 둔다 (context가 바뀌어도 system 부분은 다시 쓴다)
            system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            output_config={"effort": effort},
            messages=[{"role": "user", "content": content}],
            output_format=schema,
            **extra,
        )
        _record(schema.__name__, time.perf_counter() - t0, getattr(resp, "usage", None), model)
    except anthropic.RateLimitError as e:
        raise LLMUnavailable(f"요청 한도 초과: {e}") from e
    except anthropic.APIStatusError as e:
        raise LLMUnavailable(f"API 오류 {e.status_code}: {e.message}") from e
    except anthropic.APIConnectionError as e:
        raise LLMUnavailable(f"연결 실패: {e}") from e
    if resp.stop_reason == "refusal":
        raise LLMUnavailable("모델이 응답을 거절함")
    if resp.stop_reason == "max_tokens" or resp.parsed_output is None:
        raise LLMUnavailable("응답이 잘렸거나 형식이 맞지 않음")
    return resp.parsed_output
