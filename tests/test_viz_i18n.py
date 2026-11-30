"""차트·표 라벨 번역(viz_i18n)과 하드코딩 사전 우선 번역(i18n.tr)."""
import json
import sys
from pathlib import Path

import httpx
import pandas as pd
import plotly.express as px

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
import i18n  # noqa: E402
import viz_i18n as V  # noqa: E402

from agents import relmap  # noqa: E402


def test_terms_and_patterns():
    assert V.t("A 분산 구조", api=False) == "A Distributed"
    assert V.t("구조=B 교권보호단<br>지표=%{x}<extra></extra>", api=False) == \
        "Structure=B Protection Unit<br>Metric=%{x}<extra></extra>"
    assert V.t("줄인 종결까지 (근무일)", api=False) == "Reduction in Time to closure (workdays)"
    assert V.t("경기도수원교육지원청<br>사안 23건 · 위원회 대기 33.2일 · 종결 24.1일", api=False) == \
        "Suwon District Office<br>23 cases · committee wait 33.2 d · closure 24.1 d"
    assert V.t("2024년", api=False) == "2024"
    assert V.t("no hangul") == "no hangul"


def test_figure_labels_translated():
    df = pd.DataFrame({"시도": ["경기", "서울"], "건수": [3, 4], "출처": ["교육부 원자료", "교육부 원자료"]})
    fig = px.bar(df, x="시도", y="건수", color="출처", title="교권보호위원회 심의 건수")
    out = V.fig(fig, api=False)
    blob = json.dumps(out.to_plotly_json(), ensure_ascii=False, default=str)
    assert "Protection committee cases" in blob and "Gyeonggi" in blob and "MOE raw data" in blob
    assert not V.HANGUL.search(json.dumps(out.layout.to_plotly_json(), ensure_ascii=False, default=str)
                               .replace("template", ""))


def test_frame_columns_and_cells():
    df = pd.DataFrame({"시도": ["경기", "부천초등학교"], "건수": [1, 2]})
    out = V.frame(df, api=False)
    assert list(out.columns) == ["Province", "Cases"]
    assert out["Province"].tolist() == ["Gyeonggi", "부천초등학교"]   # 고유명사는 그대로


def test_relmap_english_has_no_korean():
    for k in relmap.LAYOUT:
        svg = relmap.svg(k, lang="en")
        assert not V.HANGUL.search(svg), k
        assert not V.HANGUL.search(relmap.legend_html("en") + relmap.note(k, "en"))
        assert V.HANGUL.search(relmap.svg(k))   # 한국어 기본값은 그대로


def test_tr_uses_hardcoded_dictionary_without_api(monkeypatch):
    calls = []
    monkeypatch.setattr(i18n, "lang", lambda: "en")
    monkeypatch.setattr(i18n, "api_key", lambda: "k")
    monkeypatch.setattr(i18n, "translate_many", lambda texts, *a, **k: calls.append(texts) or texts)
    assert i18n.tr("가설과 검증") == "Hypotheses and tests"
    assert i18n.tr('<span class="t">가설과 검증</span>') == '<span class="t">Hypotheses and tests</span>'
    assert calls == []


def test_tr_html_sends_only_missing_text_once(monkeypatch, tmp_path):
    sent = []

    def handler(req):
        body = json.loads(req.content)
        sent.append(body["q"])
        return httpx.Response(200, json={"data": {"translations": [{"translatedText": "EN"} for _ in body["q"]]}})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    real = i18n.translate_many
    monkeypatch.setattr(i18n, "lang", lambda: "en")
    monkeypatch.setattr(i18n, "api_key", lambda: "k")
    monkeypatch.setattr(i18n, "_cache_path", lambda t: tmp_path / f"i18n_{t}.json")
    monkeypatch.setattr(i18n, "translate_many", lambda texts, target="en", **k: real(texts, target, key="k", client=client))
    i18n._cache.clear()
    i18n._loaded.clear()
    html = '<svg><text x="1">가설과 검증</text><text>처음 보는 문장 하나</text><text>처음 보는 문장 둘</text></svg>'
    out = i18n.tr(html)
    assert out == '<svg><text x="1">Hypotheses and tests</text><text>EN</text><text>EN</text></svg>'
    assert sent == [["처음 보는 문장 둘", "처음 보는 문장 하나"]]   # 한 번에, 태그 없이
    # 디스크 캐시에 남아 다음 프로세스에서는 API를 부르지 않는다
    i18n._cache.clear()
    i18n._loaded.clear()
    assert i18n.tr(html) == out and len(sent) == 1
