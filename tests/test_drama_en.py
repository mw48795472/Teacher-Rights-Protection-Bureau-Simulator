import re

import yaml

from agents import drama_en, drama_styles
from agents.drama import build_script, script_text
from agents.runner import run_agents
from collector.pipeline import load_seed
from rag.retriever import Retriever

SPEC = yaml.safe_load(open("config/scenarios.yaml", encoding="utf-8"))["scenarios"][0]
HANGUL = re.compile(r"[가-힣]")


def _script(monkeypatch, key="drama"):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    drama_en._cache.clear()
    return build_script(run_agents(SPEC, key, Retriever(load_seed()), 20), SPEC["name"])


def _visible(html: str) -> str:
    return re.sub(r"<[^>]+>", " ", re.sub(r"<style>.*?</style>", "", html, flags=re.S))


def test_offline_english_script_has_no_korean_and_keeps_story(monkeypatch):
    for key in ("integrated", "distributed", "drama"):
        sc = _script(monkeypatch, key)
        en = drama_en.english(sc)
        text = script_text(en)
        assert not HANGUL.search(text), [l for l in text.splitlines() if HANGUL.search(l)]
        for style in drama_styles.STYLES:
            assert not HANGUL.search(_visible(drama_styles.html(en, style))), (key, style)
        ko = [x for _, xs in sc.acts for x in xs]
        got = [x for _, xs in en.acts for x in xs]
        assert [x.no for x in got] == [x.no for x in ko] and [x.actor for x in got] == [x.actor for x in ko]
        assert [x.decision for x in got] == [x.decision for x in ko]
        assert en.title.startswith("Case No. 1") and "## Epilogue" in text and "S#1." in text


def test_english_names_match_relationship_map_and_captions_are_rebuilt(monkeypatch):
    en = drama_en.english(_script(monkeypatch))
    text = script_text(en)
    assert "Bureau agent: (radio)" in text and "Lead officer" not in text
    assert "Compliance: Blocked (beyond its authority) → Superintendent should file a criminal complaint instead" in text
    assert "But it never gets that far." in text
    web = drama_styles.html(en, "webtoon")
    assert "BLOCKED!" in web and "VIOLATION!" in web and 'class="bal radio"' in web
    assert "Epilogue" in web and "Law or ordinance blocked 3 of 15 actions" in web


def test_one_claude_call_translates_whole_script_and_bad_rows_fall_back(monkeypatch):
    sc = _script(monkeypatch)
    calls = []

    def fake(p):
        calls.append(p)
        rows = [drama_en.SceneEN(no=s["no"], direction=f"Does thing {s['no']}.", line=f"Line {s['no']}!")
                for s in p["scenes"]]
        rows[0].line = "아직 한국어"     # 한국어가 남은 칸은 사전으로 대신 옮긴다
        return drama_en.ScriptEN(scenes=rows, conditions=["check the statute" for _ in p["conditions"]])

    monkeypatch.setattr(drama_en, "_claude", fake)
    en = drama_en.english(sc)
    assert len(calls) == 1 and len(calls[0]["scenes"]) == sum(len(xs) for _, xs in sc.acts)
    assert calls[0]["glossary"]["교권보호국 요원"] == "Bureau agent"
    assert all("그러나" not in s["direction"] for s in calls[0]["scenes"])
    scenes = [x for _, xs in en.acts for x in xs]
    assert scenes[0].line.startswith("So my kid's the only one")
    assert scenes[1].line == "Line 2!"
    blocked = [x for x in scenes if x.decision == "차단"]
    assert blocked and all(x.direction.endswith("But it never gets that far.") for x in blocked)
    assert "Allowed with conditions (check the statute)" in script_text(en)
    drama_en.english(sc)
    assert len(calls) == 1   # 같은 대본은 다시 부르지 않는다


def test_machine_translation_only_for_text_missing_from_dictionary(monkeypatch):
    sc = _script(monkeypatch)
    sc.acts[0][1][0].line = "새로 쓴 대사"
    sent = []

    def mt(xs):
        sent.extend(xs)
        return [f"MT({x})" for x in xs]

    en = drama_en.english(sc, translate=mt)
    assert sent == ["새로 쓴 대사"]
    assert en.acts[0][1][0].line == "MT(새로 쓴 대사)"


def test_korean_script_rendering_unchanged(monkeypatch):
    sc = _script(monkeypatch)
    assert sc.lang == "ko" and "등장인물" in script_text(sc)
    web = drama_styles.html(sc, "webtoon")
    assert "막혔다!" in web and "에필로그" in web
