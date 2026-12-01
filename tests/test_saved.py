import yaml

from agents import drama_en, saved
from agents.drama import build_script, script_text
from agents.precompute import main as precompute
from agents.runner import DEFAULT_TURNS, run_agents
from collector.pipeline import load_seed
from rag.retriever import Retriever

SPECS = yaml.safe_load(open("config/scenarios.yaml", encoding="utf-8"))["scenarios"]


def test_saved_runs_round_trip_with_english(monkeypatch, tmp_path):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert precompute(["--offline", "--only", "1", "--out", str(tmp_path)]) == 0
    r = Retriever(load_seed())
    got = saved.load(SPECS[0], r, base=tmp_path)
    assert got and set(got.runs) == {"distributed", "integrated", "drama"} and got.max_turns == DEFAULT_TURNS
    for k, run in got.runs.items():
        fresh = run_agents(SPECS[0], k, r, DEFAULT_TURNS)
        assert run.metrics == fresh.metrics and run.closed == fresh.closed
        assert script_text(build_script(run, SPECS[0]["name"])) == script_text(build_script(fresh, SPECS[0]["name"]))
        assert run.turns[0].review.evidence      # 근거 자료도 다시 붙는다
    # 저장된 English 대본이 캐시에 들어가 다시 옮기지 않는다
    drama_en._cache.clear()
    got = saved.load(SPECS[0], r, base=tmp_path)
    ko = build_script(got.runs["drama"], SPECS[0]["name"])
    assert drama_en.english(ko) is drama_en._cache[drama_en._key(ko)]
    assert script_text(drama_en.english(ko)) == script_text(got.scripts_en["drama"])


def test_saved_result_ignored_when_scenario_text_changes(monkeypatch, tmp_path):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    precompute(["--offline", "--only", "2", "--out", str(tmp_path), "--no-english"])
    assert saved.load(SPECS[1], base=tmp_path)
    assert saved.load({**SPECS[1], "description": "바뀐 설명"}, base=tmp_path) is None
    assert saved.load(SPECS[2], base=tmp_path) is None


def test_precompute_refuses_without_key(monkeypatch, tmp_path):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr("agents.precompute.load_dotenv", lambda *a, **k: None)
    assert precompute(["--out", str(tmp_path)]) == 2
    assert not list(tmp_path.iterdir())


def test_precompute_skips_existing(monkeypatch, tmp_path, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    precompute(["--offline", "--only", "1", "--out", str(tmp_path), "--no-english"])
    precompute(["--offline", "--only", "1", "--out", str(tmp_path), "--no-english"])
    assert "건너뜀" in capsys.readouterr().out
