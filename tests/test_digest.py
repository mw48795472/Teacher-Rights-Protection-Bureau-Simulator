from agents import digest
from agents.runner import run_agents
from tests.test_agents import SPEC, _r


def _runs(monkeypatch, keys=("integrated", "distributed", "drama")):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    return {k: run_agents(SPEC, k, _r(), 26) for k in keys}


def test_key_moments_are_short_and_keep_blocks(monkeypatch):
    runs = _runs(monkeypatch)
    for run in runs.values():
        ms = digest.key_moments(run)
        moments = [m for m in ms if isinstance(m, digest.Moment)]
        assert len(moments) < len(run.turns)          # 줄어든다
        assert all(len(m.what) <= 48 for m in moments)
    blocked = [m for m in digest.key_moments(runs["drama"]) if isinstance(m, digest.Moment) and m.badge == "차단"]
    assert {m.intent for m in blocked} >= {"물리적제지", "사실조사"}


def test_theory_rows_match_hypotheses_offline(monkeypatch):
    rows = {r["가설"]: r for r in digest.theory_rows(_runs(monkeypatch))}
    assert list(rows) == ["H6 · 창구", "H6 · 후속 절차", "H6 · 법적 권한", "참고"]  # 분산 → 교권보호단이 중심, 드라마식은 참고
    assert all(r["판정"] == "부합" for r in rows.values())
    t = digest.takeaway(list(rows.values()))
    assert "전담관" in t and "분산" in t and "Chandler" in t


def test_theory_rows_default_pair_has_no_drama_row(monkeypatch):
    rows = digest.theory_rows(_runs(monkeypatch, ("distributed", "integrated")))
    assert [r["가설"] for r in rows] == ["H6 · 창구", "H6 · 후속 절차", "H6 · 법적 권한"]


def test_theory_rows_without_distributed_keep_only_reference(monkeypatch):
    rows = digest.theory_rows(_runs(monkeypatch, ("integrated", "drama")))
    assert [r["가설"] for r in rows] == ["참고"]
    assert "전담관" in digest.takeaway(rows) and "분산" not in digest.takeaway(rows)


def test_relmap_svg_has_every_role_and_run_counts(monkeypatch):
    from agents import relmap
    from agents.roles import STRUCTURES
    runs = _runs(monkeypatch)
    for k, run in runs.items():
        static = relmap.svg(k)
        assert static.startswith("<svg") and static.endswith("</svg>")
        for role in relmap.LAYOUT[k]["pos"]:
            assert (role in STRUCTURES[k].roles or role in relmap.STUDENTS) and relmap.NODE[role][2] in static
        assert ">5<" in relmap.svg("distributed", runs["distributed"])  # 선생님이 5번 움직임
    assert "✕" in relmap.svg("drama") and 'stroke-dasharray="7 5"' not in relmap.svg("integrated")


def test_relmap_shows_students():
    from agents import relmap
    for k in relmap.LAYOUT:
        out = relmap.svg(k)
        assert "학생 A" in out and "학생 B" in out and "다툼" in out and "내 아이" in out


def test_relmap_student_interactions_by_structure():
    from agents import relmap
    edges = {k: {(e[0], e[1]): (e[2], e[3]) for e in v["edges"]} for k, v in relmap.LAYOUT.items()}
    assert edges["drama"][("교권보호국 요원", "학생 B")][0] == "blocked"
    assert edges["drama"][("교권보호국 요원", "반 친구들")][0] == "covert"
    assert edges["drama"][("교권보호국 요원", "학생 A")][0] == "covert"
    assert edges["integrated"][("상근 전담관", "학생 A")][0] == "none"
    for k in ("integrated", "distributed"):
        assert edges[k][("학교장", "학생 B")][0] == "plain"



def test_max_turns_capped_at_25():
    from agents.runner import MAX_TURNS
    assert MAX_TURNS == 25
    run = run_agents(SPEC, "integrated", _r(), max_turns=99)
    assert len(run.turns) <= 25


def test_relmap_styles_render_every_role():
    from agents import relmap, relmap_styles
    for style in relmap_styles.STYLES:
        for k in relmap.LAYOUT:
            out = relmap.svg(k, style=style)
            assert out.startswith("<svg") and out.endswith("</svg>")
            if style != "emoji":
                assert "🕵" not in out and "👩" not in out
