"""에이전트 시뮬레이션 예상 대기 시간.

두 구조는 동시에 돌기 때문에 전체 시간은 '긴 쪽 구조 하나'의 순차 호출 시간이다.
한 구조의 호출 수는 최대 행동 수에 거의 비례한다 (행위자는 차례마다, 심사는 애매한 행동만, 대기 응답은 버려짐).
- 아직 잰 적이 없으면: 최대 행동 수 × CALLS_PER_TURN × DEFAULT_CALL_SEC (추정)
- 이 서버에서 실행한 적이 있으면: 최근 실행의 '최대 행동 1회당 걸린 시간'으로 다시 계산 (실측)
"""
from __future__ import annotations

import threading
from collections import deque

CALLS_PER_TURN = 1.45    # 최대 행동 20회 기준 교권보호단 29회 호출 (행위자 23 + 심사 6)
DEFAULT_CALL_SEC = 5.0   # 실측 전 가정값 (effort low, 구조화 출력, 조연은 Haiku라 더 빠를 수 있음). 실측이 쌓이면 쓰지 않는다

_runs: deque[tuple[int, float, int]] = deque(maxlen=20)  # (최대 행동 수, 걸린 초, 호출 수)
_lock = threading.Lock()


def record(max_turns: int, seconds: float, calls: int) -> None:
    """Claude를 실제로 부른 실행만 기록한다 (캐시된 결과·오프라인 실행은 시간이 0에 가까워 제외)."""
    if calls <= 0 or max_turns <= 0:
        return
    with _lock:
        _runs.append((max_turns, seconds, calls))


def reset() -> None:
    with _lock:
        _runs.clear()


def estimate(max_turns: int) -> dict:
    """예상 시간(초)과 예상 호출 수. measured=True면 이 서버의 최근 실측 기준."""
    with _lock:
        runs = list(_runs)
    if runs:
        sec_per_turn = sum(s for _, s, _ in runs) / sum(t for t, _, _ in runs)
        calls_per_turn = sum(c for _, _, c in runs) / sum(t for t, _, _ in runs)
        return {"seconds": max_turns * sec_per_turn, "calls": round(max_turns * calls_per_turn),
                "measured": True, "runs": len(runs)}
    calls = round(max_turns * CALLS_PER_TURN)
    return {"seconds": calls * DEFAULT_CALL_SEC, "calls": calls, "measured": False, "runs": 0}


def fmt(seconds: float) -> str:
    s = max(0, int(round(seconds)))
    if s < 60:
        return f"{s}초"
    m, s = divmod(s, 60)
    return f"{m}분" + (f" {s}초" if s else "")
