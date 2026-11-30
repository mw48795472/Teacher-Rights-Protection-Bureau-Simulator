import yaml

from agents import actors, compliance
from agents.models import Action, Verdict
from agents.runner import route_trigger, run_agents
from agents.roles import STRUCTURES
from collector.pipeline import load_seed
from rag.retriever import Retriever

SPEC = yaml.safe_load(open("config/scenarios.yaml", encoding="utf-8"))["scenarios"][0]


def _r():
    return Retriever(load_seed())


def test_offline_drama_model_is_blocked_on_physical_force_and_investigation(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    run = run_agents(SPEC, "drama", _r(), 20)
    blocked = {t.review.action.intent: t.review.verdict for t in run.turns if t.review.verdict.decision == "차단"}
    assert {"물리적제지", "사실조사"} <= set(blocked)
    assert "ord-15" in blocked["사실조사"].cited_ids
    assert run.mode == "offline"


def test_distributed_structure_leaves_protection_unhandled(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    run = run_agents(SPEC, "distributed", _r(), 20)
    assert run.metrics["교육활동 침해 탐지"] >= 1
    assert run.metrics["처리 주체 없는 후속 절차"] >= 1
    integrated = run_agents(SPEC, "integrated", _r(), 20)
    assert integrated.metrics["처리 주체 없는 후속 절차"] == 0


def test_trigger_routing():
    assert route_trigger("위원회", STRUCTURES["integrated"]) == "상근 전담관"
    assert route_trigger("보호조치", STRUCTURES["distributed"]) is None
    assert route_trigger("수사기관", STRUCTURES["drama"]) == "교육감"


def test_llm_mode_block_reroutes_to_alternative_actor(monkeypatch):
    """LLM 응답을 대신 넣어 실행기 배선을 확인한다 (실제 API 호출 없음)."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    calls = []

    def fake(system, user, schema, effort="medium", max_tokens=8000, context="", model=None):
        calls.append(schema.__name__)
        if schema is Verdict:
            if "상근 전담관" in user.split("## 심사할 행동")[1][:40]:
                return Verdict(decision="차단", category="권한 초과", cited_ids=["ord-15", "없는-id"],
                               reason="조사권 없음", condition="", alternative_intent="위원회심의요청",
                               alternative_actor="상근 전담관", triggers=["위원회"])
            return Verdict(decision="허용", category="적법", cited_ids=[], reason="ok", condition="",
                           alternative_intent="", alternative_actor="", triggers=[])
        role = system.split("'")[1]
        if role == "상근 전담관":
            return Action(intent="사실조사", description="학부모 진술을 받는다", target="학부모",
                          notify=["외부인"], rationale="")
        return Action(intent="지원요청", description="도움 요청", target="",
                      notify=["상근 전담관"], rationale="")

    monkeypatch.setattr(compliance, "call_structured", fake)
    monkeypatch.setattr(actors, "call_structured", fake)
    run = run_agents(SPEC, "integrated", _r(), 5)
    assert run.mode == "llm"
    lead_turns = [t for t in run.turns if t.actor == "상근 전담관"]
    assert lead_turns and lead_turns[0].review.verdict.cited_ids == ["ord-15"]  # 없는 id는 걸러짐
    assert all(n != "외부인" for t in run.turns for n in t.review.action.notify)
    # 차단되면 대안 역할(상근 전담관)이 바로 다음 차례를 받는다
    i = run.turns.index(lead_turns[0])
    assert run.turns[i + 1].actor == "상근 전담관"
    assert {"Action", "Verdict"} <= set(calls)


def test_call_structured_caches_fixed_prefix(monkeypatch):
    """고정된 지침(system)과 사안(context)에 캐시 지점을 두고, 매번 바뀌는 내용은 그 뒤에 보낸다."""
    from types import SimpleNamespace
    from agents import llm

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.delenv("ANTHROPIC_MODEL", raising=False)
    seen = {}

    def parse(**kw):
        seen.update(kw)
        usage = SimpleNamespace(input_tokens=10, cache_read_input_tokens=90, cache_creation_input_tokens=0, output_tokens=5)
        return SimpleNamespace(stop_reason="end_turn", parsed_output="ok", usage=usage)

    monkeypatch.setattr(llm, "_client", SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(parse=parse))))
    llm.reset_stats()
    assert llm.call_structured("지침", "진행", Verdict, context="사안") == "ok"
    assert seen["model"] == "claude-sonnet-5-5"
    assert seen["system"][0]["cache_control"] == {"type": "ephemeral"}
    first, last = seen["messages"][0]["content"]
    assert first == {"type": "text", "text": "사안", "cache_control": {"type": "ephemeral"}}
    assert last == {"type": "text", "text": "진행"}
    s = llm.stats_summary()
    assert s["호출 수"] == 1 and s["캐시 적중률"] == 0.9


def test_minor_roles_use_haiku_without_fallback(monkeypatch):
    """조연은 Haiku(서버 fallback 없이), 주연·심사는 기본 모델(fallback 포함)로 부른다."""
    from types import SimpleNamespace
    from agents import llm
    from agents.actors import ActorAgent
    from agents.roles import STRUCTURES

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.delenv("ANTHROPIC_MODEL", raising=False)
    monkeypatch.delenv("ANTHROPIC_MINOR_MODEL", raising=False)
    s = STRUCTURES["integrated"]
    assert ActorAgent("상근 전담관", s).model == "claude-sonnet-5-5"
    assert ActorAgent("학부모", s).model == "claude-sonnet-5-5"
    assert ActorAgent("학교장", s).model == "claude-haiku-5-5"
    seen = []

    def parse(**kw):
        seen.append(kw)
        return SimpleNamespace(stop_reason="end_turn", parsed_output="ok", usage=None)

    monkeypatch.setattr(llm, "_client", SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(parse=parse))))
    llm.call_structured("s", "u", Verdict, model="claude-haiku-5-5")
    llm.call_structured("s", "u", Verdict)
    assert seen[0]["model"] == "claude-haiku-5-5" and "fallbacks" not in seen[0] and "betas" not in seen[0]
    assert seen[1]["model"] == "claude-sonnet-5-5" and seen[1]["fallbacks"] == "default"


def test_waiting_role_not_reasked_without_news(monkeypatch):
    """'지켜본다'로 대기한 역할은 구체적인 요청이 오거나 행동이 3개 더 쌓이기 전에는 다시 부르지 않는다."""
    from agents import runner

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    asked = []

    def fake(system, user, schema, effort="medium", max_tokens=8000, context="", model=None):
        if schema is Verdict:
            return Verdict(decision="허용", category="적법", cited_ids=[], reason="ok", condition="",
                           alternative_intent="", alternative_actor="", triggers=[])
        role = system.split("'")[1]
        asked.append((role, user.count("\n") if "(아직 없음)" not in user else 0))
        if role == "학교장":   # 알림만 받고 매번 지켜보기만 하는 조연
            return Action(intent="기타", description="지켜본다", target="", notify=[], rationale="")
        return Action(intent="지원요청", description="도움 요청", target="", notify=["학교장"], rationale="")

    monkeypatch.setattr(compliance, "call_structured", fake)
    monkeypatch.setattr(actors, "call_structured", fake)
    run = runner.run_agents(SPEC, "integrated", _r(), 12)
    principal = [n for n, (r, _) in enumerate(asked) if r == "학교장"]
    acted = [i for i, (r, _) in enumerate(asked) if r != "학교장"]
    # 학교장은 매 행동마다 알림을 받지만, 대기한 뒤에는 행동이 3개 쌓일 때마다만 다시 묻는다
    for a, b in zip(principal, principal[1:]):
        assert sum(a < i < b for i in acted) >= runner.WAIT_REASK_AFTER
    assert run.skipped_waits > 0
