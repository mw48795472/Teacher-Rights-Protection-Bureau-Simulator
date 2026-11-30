import yaml

from agents.drama import build_script, script_text
from agents.runner import run_agents
from collector.pipeline import load_seed
from rag.retriever import Retriever

SPEC = yaml.safe_load(open("config/scenarios.yaml", encoding="utf-8"))["scenarios"][0]


def test_script_follows_run_and_shows_blocks_as_captions(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    run = run_agents(SPEC, "drama", Retriever(load_seed()), 20)
    sc = build_script(run, SPEC["name"])
    scenes = [x for _, xs in sc.acts for x in xs]
    assert [x.no for x in scenes] == [t.n for t in run.turns]
    assert sc.acts[0][0].startswith("제1막")
    blocked = [x for x in scenes if x.decision == "차단"]
    assert blocked and all("차단" in x.caption and "실행되지 못한다" in x.direction for x in blocked)
    assert all(x.line for x in scenes)
    text = script_text(sc)
    assert "S#1." in text and "[자막]" in text and "에필로그" in text


def test_every_style_renders_all_scenes_and_verdicts(monkeypatch):
    from agents import drama_styles
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    run = run_agents(SPEC, "drama", Retriever(load_seed()), 20)
    sc = build_script(run, SPEC["name"])
    scenes = [x for _, xs in sc.acts for x in xs]
    for style in drama_styles.STYLES:
        out = drama_styles.html(sc, style)
        assert all(x.line.replace('"', "&quot;").replace("'", "&#x27;") in out for x in scenes), style
        assert "차단" in out and sc.ending in out
    assert "<svg" not in drama_styles.html(sc, "webtoon")  # st.html 이 걸러 내므로 그림은 data URI 로


def test_webtoon_loads_only_used_glyphs_and_each_face_once(monkeypatch):
    from agents import drama_styles
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    sc = build_script(run_agents(SPEC, "drama", Retriever(load_seed()), 20), SPEC["name"])
    out = drama_styles.html(sc, "webtoon")
    assert "family=Jua&text=" in out and out.count("data:image/svg+xml") == len({x.actor for _, xs in sc.acts for x in xs})
    sc.acts[0][1][0].line = "".join(chr(0xAC00 + i) for i in range(drama_styles.MAX_SUBSET + 1))
    big = drama_styles.html(sc, "webtoon")
    assert "family=Jua&text=" not in big and "family=Jua&family=Gowun+Dodum&display" in big
