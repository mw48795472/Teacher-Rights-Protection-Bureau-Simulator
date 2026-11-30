"""홈 1~3장 자료(config/reorg.yaml): 합계·순서·시뮬레이션 지표 연결이 맞는지."""
import yaml

from sim.metrics import METRICS

R = yaml.safe_load(open("config/reorg.yaml", encoding="utf-8"))


def test_totals_add_up():
    assert sum(p["n"] for p in R["composition"]["parts"]) == R["composition"]["total"] == 300
    assert sum(a["n"] for a in R["regions"]["areas"]) == 300
    assert sum(t["n"] for t in R["intake"]["types"]) == R["intake"]["total"]


def test_timeline_in_order():
    dates = [r["date"] for r in R["timeline"]]
    assert dates == sorted(dates)
    assert {r["phase"] for r in R["timeline"]} == {"정책 구상", "조직·인력 구성", "현장 운영", "제도화"}


def test_sim_links_are_real_metrics():
    for p in R["process"]:
        assert set(p["metrics"]) <= set(METRICS)
    for c in R["chandler"]:
        assert c["metric"] in METRICS


def test_ordinance_toggles_are_structure_params():
    b = yaml.safe_load(open("sim/structures/B_gyeonggi.yaml", encoding="utf-8"))["params"]
    for o in R["ordinance"]:
        if o.get("toggle"):
            assert o["toggle"] in b


def test_flow_mapping_values_not_cut_by_commas():
    """YAML 흐름 매핑에서 쉼표가 든 값을 따옴표 없이 쓰면 뒤가 잘린다."""
    assert "," in R["summary3"][2]["text"]
    assert "," in next(o for o in R["ordinance"] if o["art"] == "제15조")["what"]
    assert all(len(r["v"]) == len(R["roles"]["columns"]) for r in R["roles"]["rows"])


def test_raw_data_derived_figures():
    import sys
    sys.path.insert(0, "app")
    import reorg
    sl = reorg.staffing_load()
    assert sl["officers"] == 300 and sl["offices"] == 25
    assert round(sl["teachers_per"]) == round(sl["teachers"] / 300)
    ir = reorg.intake_rate()
    assert ir["days"] == 45  # 2026.8.24 ~ 10.8
    assert ir["kbw_year"] == 1054
