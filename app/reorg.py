"""홈 1~3장: 도입 배경, 조직개편, 이론 적용(개방체계·Chandler).

내용은 config/reorg.yaml (팀 발표 원고 1~3장)에서 읽는다. 시뮬레이션 수치가 필요한 도식(지원 프로세스,
투입–환류 모형, Chandler 연결도)은 홈이 이미 돌린 기본 설정 결과(A 분산 구조, B 교권보호단)를 받아 쓴다.
"""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yaml

from datetime import date

import i18n
import viz_i18n
from common import ROOT
from sim.metrics import METRICS

R = yaml.safe_load((ROOT / "config" / "reorg.yaml").read_text(encoding="utf-8"))

# 팀 슬라이드 색(남색·청록·겨자)을 색각 검사를 통과하도록 조정한 값. 범주 순서 고정.
BLUE, TEAL, MUSTARD, SLATE = "#1f63a8", "#2a9d8f", "#d08a1e", "#5b6b82"
PHASE = {"정책 구상": BLUE, "조직·인력 구성": TEAL, "현장 운영": MUSTARD, "제도화": SLATE}
KIND = {"일반환경": BLUE, "과업환경": TEAL, "정책환경": MUSTARD, "경기도교육청": SLATE}
SRC_TAG = {
    "real": '<span class="h-tag real">📏 실측</span>',
    "team": '<span class="h-tag team">📋 팀 발표 자료</span>',
    "diagram": '<span class="h-tag diag">📐 분석 도식</span>',
}
FONT = dict(family="Pretendard, 'Noto Sans KR', sans-serif")

CSS = """
<style>
.h-tag.team {background: rgba(31,99,168,.12); color: #1f63a8;}
.h-tag.diag {background: rgba(91,107,130,.15); color: #5b6b82;}
.r-spine {position: sticky; top: 2.9rem; z-index: 50; display: flex; flex-wrap: wrap; gap: 4px; align-items: center;
          padding: 8px 12px; margin: 0 0 18px; border-radius: 12px; font-size: .86rem;
          background: rgba(255,255,255,.92); backdrop-filter: blur(6px);
          border: 1px solid rgba(128,128,128,.22);}
@media (prefers-color-scheme: dark) {.r-spine {background: rgba(14,17,23,.92);}}
.r-spine a {text-decoration: none; color: inherit; padding: 3px 10px; border-radius: 999px; font-weight: 600;
            background: rgba(31,99,168,.08);}
.r-spine a:hover {background: rgba(31,99,168,.18);}
.r-spine a .c {font-size: .86rem; opacity: .82; margin-left: 4px;}
.r-spine i {opacity: .45; font-style: normal;}
.r-ch {margin: 44px 0 6px; padding: 14px 18px; border-radius: 14px; display: flex; gap: 14px; align-items: baseline;
       background: linear-gradient(90deg, rgba(31,99,168,.12), rgba(31,99,168,0)); border-left: 5px solid #1f63a8;}
.r-ch .n {font-size: 1.6rem; font-weight: 800; color: #1f63a8;}
.r-ch .t {font-size: 1.35rem; font-weight: 800;}
.r-ch .m {margin-left: auto; font-size: .86rem; opacity: .82;}
.r-key {margin: 14px 0 4px; padding: 12px 16px; border-radius: 10px; border-left: 4px solid #2a9d8f;
        background: rgba(42,157,143,.08); font-size: .95rem; line-height: 1.6;}
.r-key b {color: #2a9d8f;}
.r-flow {display: grid; gap: 8px; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); counter-reset: f;}
.r-flow .st:before {counter-increment: f; content: counter(f); float: right; font-size: .86rem; font-weight: 700; opacity: .4;}
.r-flow .st { border: 1px solid rgba(128,128,128,.22); border-top: 4px solid var(--c);
             border-radius: 10px; padding: 10px 12px; background: rgba(128,128,128,.03);}
.r-flow .st .w {font-size: .86rem; font-weight: 700; color: var(--c);}
.r-flow .st .h {font-weight: 700; font-size: .92rem; margin: .2rem 0;}
.r-flow .st .d {font-size: .86rem; opacity: .82; line-height: 1.45;}
.r-flow .ar {align-self: center; opacity: .45; font-weight: 700;}
.r-leg {display: flex; flex-wrap: wrap; gap: 12px; font-size: .86rem; opacity: .82; margin: 8px 0 0;}
.r-leg span:before {content: ""; display: inline-block; width: 10px; height: 10px; border-radius: 3px;
                    background: var(--c); margin-right: 5px; vertical-align: -1px;}
.r-org {display: grid; gap: 10px; grid-template-columns: 1fr 1fr; align-items: start;}
@media (max-width: 760px) {.r-org {grid-template-columns: 1fr;}}
.r-box {border: 1px solid rgba(128,128,128,.25); border-radius: 12px; padding: 12px 14px; background: rgba(128,128,128,.03);}
.r-box h5 {margin: 0 0 .5rem; padding: 0; font-size: .95rem;}
.r-box.top {text-align: center; border-color: rgba(31,99,168,.45); background: rgba(31,99,168,.07);}
.r-box.mid {text-align: center; border-color: rgba(42,157,143,.5); background: rgba(42,157,143,.08);}
.r-box .s {font-size: .86rem; opacity: .82;}
.r-row {display: grid; gap: 8px; grid-template-columns: repeat(auto-fit, minmax(145px, 1fr));}
.r-row.two {grid-template-columns: 1fr 1fr;}
.r-down {text-align: center; opacity: .5; font-weight: 700; margin: 4px 0; font-size: .9rem;}
.r-warn {color: #c0392b; font-weight: 700; font-size: .88rem; text-align: center; margin-top: 8px;}
.r-steps {display: grid; gap: 8px; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));}
.r-steps .sp { border: 1px solid rgba(128,128,128,.25); border-radius: 12px; padding: 10px 12px;
              display: flex; flex-direction: column; gap: 4px; background: rgba(128,128,128,.03);}
.r-steps .sp.hl {border-color: rgba(42,157,143,.6); background: rgba(42,157,143,.07);}
.r-steps .no {width: 24px; height: 24px; border-radius: 50%; background: #1f63a8; color: #fff; font-size: .86rem;
              font-weight: 700; display: flex; align-items: center; justify-content: center;}
.r-steps .sp.hl .no {background: #2a9d8f;}
.r-steps .h {font-weight: 700;} .r-steps .d {font-size: .86rem; opacity: .82;}
.r-steps .mt {margin-top: auto; padding-top: 6px; border-top: 1px dashed rgba(128,128,128,.3); font-size: .86rem;}
.r-steps .mt div {margin-top: 3px;} .r-steps .mt div b {display: block;}
.r-steps .mt b {font-variant-numeric: tabular-nums;}
.r-steps .ar {align-self: center; opacity: .45; font-weight: 700;}
.r-ord {display: grid; gap: 10px; grid-template-columns: repeat(auto-fit, minmax(195px, 1fr));}
.r-ord .g h5 {margin: 0 0 .4rem; padding: 0; font-size: .86rem; opacity: .82;}
.r-ord .a {border: 1px solid rgba(128,128,128,.22); border-radius: 9px; padding: 7px 10px; margin-bottom: 6px;
           font-size: .86rem; line-height: 1.4;}
.r-ord .a b {color: #1f63a8; margin-right: 4px;}
.r-ord .a.on {border-color: rgba(208,138,30,.7); background: rgba(208,138,30,.08);}
.r-ord .tg {display: inline-block; font-size: .86rem; font-weight: 700; padding: 0 7px; border-radius: 999px;
            background: rgba(208,138,30,.18); color: #9a6410; margin-left: 4px;}
.r-tbl {width: 100%; border-collapse: collapse; font-size: .86rem;}
.r-tbl th, .r-tbl td {border-bottom: 1px solid rgba(128,128,128,.2); padding: 8px 6px; text-align: center;}
.r-tbl th:first-child, .r-tbl td:first-child {text-align: left; font-weight: 700;}
.r-tbl th {font-size: .86rem; opacity: .82; font-weight: 600;}
.r-tbl .x {color: #c0392b; font-weight: 800;} .r-tbl .p {color: #1f63a8; font-size: 1.05rem;}
.r-tbl .o {color: #2a9d8f;}
.r-env {display: grid; gap: 10px; grid-template-columns: 1fr auto 1fr auto 1.1fr; align-items: stretch;}
@media (max-width: 760px) {.r-env {grid-template-columns: 1fr;} .r-env .ar {transform: rotate(90deg);}}
.r-env .ar {align-self: center; text-align: center; opacity: .45; font-weight: 800; font-size: 1.2rem;}
.r-env .r-box li {font-size: .86rem; margin: .15rem 0;}
.r-env .r-box ul {margin: .2rem 0 .5rem; padding-left: 1rem;}
.r-env .ef {font-size: .86rem; font-weight: 700; padding: 4px 8px; border-radius: 8px; background: rgba(128,128,128,.08);}
.r-ipo {display: grid; gap: 8px; grid-template-columns: 1fr auto 1fr auto 1fr auto 1fr; align-items: stretch;}
@media (max-width: 760px) {.r-ipo {grid-template-columns: 1fr;} .r-ipo .ar {transform: rotate(90deg);}}
.r-ipo .ar {align-self: center; opacity: .45; font-weight: 800; text-align: center;}
.r-ipo .r-box {border-top: 4px solid var(--c);}
.r-ipo .en {font-size: .86rem; opacity: .82; margin-left: 4px; font-weight: 600;}
.r-ipo ul {margin: .3rem 0 .5rem; padding-left: 1rem;} .r-ipo li {font-size: .86rem; margin: .1rem 0;}
.r-ipo .sim {font-size: .86rem; padding: 6px 8px; border-radius: 8px; background: rgba(251,146,60,.09);}
.r-back {margin-top: 6px; padding: 8px 12px; border: 2px dashed rgba(91,107,130,.5); border-radius: 12px;
         font-size: .86rem; text-align: center;}
.r-back b {color: #5b6b82;}
.r-ch3 {display: grid; gap: 8px; grid-template-columns: 1fr auto 1fr auto 1fr 1.1fr; align-items: stretch;}
@media (max-width: 760px) {.r-ch3 {grid-template-columns: 1fr;} .r-ch3 .ar {transform: rotate(90deg);}}
.r-ch3 .hd {font-size: .86rem; font-weight: 700; opacity: .82; padding: 0 2px;}
.r-ch3 .c {border: 1px solid rgba(128,128,128,.25); border-radius: 10px; padding: 9px 11px; font-size: .88rem;
           font-weight: 600; display: flex; align-items: center;}
.r-ch3 .c.s {border-left: 4px solid #1f63a8;} .r-ch3 .c.p {border-left: 4px solid #c0392b;}
.r-ch3 .c.t {border-left: 4px solid #2a9d8f;}
.r-ch3 .ar {align-self: center; opacity: .45; font-weight: 800;}
.r-ch3 .m {font-size: .86rem; border-radius: 10px; padding: 7px 10px; background: rgba(251,146,60,.09);
           display: flex; flex-direction: column; justify-content: center;}
.r-ch3 .m b {font-size: .95rem; font-variant-numeric: tabular-nums;}
.r-ch3 .m .dn {color: #1f8a4c; font-weight: 700;} .r-ch3 .m .up {color: #c0392b; font-weight: 700;}
.r-region {display: grid; gap: 8px; grid-template-areas: ". n ." "w c e" ". s ."; grid-template-columns: 1fr 1fr 1fr;}
.r-region .q {border: 1px solid rgba(128,128,128,.25); border-radius: 10px; padding: 8px; text-align: center;}
.r-region .q .l {font-size: .86rem; font-weight: 700; opacity: .82;}
.r-region .q .v {font-size: 1.25rem; font-weight: 800; font-variant-numeric: tabular-nums;}
.r-region .q .bar {height: 6px; border-radius: 4px; background: rgba(128,128,128,.18); margin-top: 4px; overflow: hidden;}
.r-region .q .bar i {display: block; height: 100%; background: #2a9d8f; border-radius: 4px;}
.r-region .c {grid-area: c; display: flex; flex-direction: column; justify-content: center; align-items: center;
              font-size: .86rem; opacity: .82;}
.r-region .c b {font-size: 1.1rem; opacity: 1;}
.r-sub {font-size: 1rem; font-weight: 700; margin: 26px 0 8px;}
.r-sub .k {font-size: .86rem; font-weight: 700; color: #1f63a8; margin-right: 6px;}
</style>
"""


def _cite(d: dict) -> str:
    c = d["cite"]
    return f'<a href="{d["url"]}" target="_blank">{c}</a>' if d.get("url") else c


def staffing_load() -> dict:
    """원자료(경기도교육청 행정구역별 학교·교원 현황 2025.4.1., 교육지원청 25곳 집계)로 전담관 1명당 담당 규모를 낸다."""
    path = ROOT / "data" / "measured" / "gyeonggi_offices.csv"
    if not path.exists():
        return {}
    d = pd.read_csv(path)
    n = sum(a["n"] for a in R["regions"]["areas"])
    return {"offices": len(d), "schools": int(d.schools.sum()), "teachers": int(d.teachers.sum()),
            "students": int(d.students.sum()), "officers": n,
            "teachers_per": d.teachers.sum() / n, "schools_per": d.schools.sum() / n}


def intake_rate() -> dict:
    """10.8까지 접수 170건을 하루 평균으로 바꾸고, 2024 경기 지역교권보호위원회 심의 건수(실측)와 같은 단위로 놓는다."""
    from sim.calibration import load as measured
    it = R["intake"]
    y, m, d = (int(x) for x in it["asof"].split("."))
    days = (date(y, m, d) - it["start"]).days
    kbw = (((measured().get("committee_by_sido") or {}).get("y2024") or {}).get("counts") or {}).get("경기")
    return {"days": days, "per_day": it["total"] / days, "kbw_year": kbw, "kbw_per_day": kbw / 365 if kbw else None,
            "kbw_same_days": kbw * days / 365 if kbw else None}


def html(s: str):
    st.markdown(f'<div class="h-wrap">{s}</div>', unsafe_allow_html=True)


def sub(k: str, title: str, tag: str = ""):
    html(f'<div class="r-sub"><span class="k">{k}</span>{title} {SRC_TAG.get(tag, "")}</div>')


def spine():
    """3장 '전체 분석 흐름'을 맨 위에 고정한 진행 바. 각 단계는 해당 장으로 이동한다."""
    parts = [f'<a href="#ch{s["ch"]}">{s["step"]}<span class="c">{s["ch"]}장</span></a>' for s in R["spine"]]
    html('<div class="r-spine">' + "<i>→</i>".join(parts) + "</div>")


def chapter(n: str):
    c = next(c for c in R["chapters"] if c["n"] == n)
    mins = f'발표 {c["mins"]}분' if c.get("mins") else ""
    html(f'<div id="ch{n}" class="r-ch"><span class="n">{n}장</span><span class="t">{c["title"]}</span>'
         f'<span class="m">{mins}</span></div>')


def legend(colors: dict) -> str:
    return '<div class="r-leg">' + "".join(f'<span style="--c:{c}">{k}</span>' for k, c in colors.items()) + "</div>"


def _layout(fig, h=300, margin=None, **kw):
    fig.update_layout(height=h, margin=margin or dict(l=10, r=10, t=36, b=10), font=FONT, paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", showlegend=False, **kw)
    fig.update_xaxes(gridcolor="rgba(128,128,128,.18)", zeroline=False)
    fig.update_yaxes(gridcolor="rgba(128,128,128,.18)", zeroline=False)
    return fig


def _chart(fig):
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


# ── 1장 ──
def chapter1():
    chapter("1")
    html(f'<div class="h-card"><span class="badge">사례 개요</span><p style="margin-top:.5rem">{R["overview"]}</p></div>')

    sub("1-3", "사회적·정책적 배경: 환경 압력에서 조직개편까지")
    steps = "".join(
        f'<div class="st" style="--c:{KIND[p["kind"]]}"><div class="w">{p["when"]} · {p["kind"]}</div>'
        f'<div class="h">{p["what"]}</div><div class="d">{p["note"]}</div></div>' for p in R["policy_flow"])
    html(f'<div class="r-flow">{steps}</div>' + legend(KIND))
    st.caption("드라마의 흥행은 직접 원인으로 단정하지 않고, 교권 문제가 주목받는 환경을 보여 주는 보조 사례로 둡니다. "
               "일반환경·과업환경 구분은 3장 개방체계이론에서 다시 봅니다.")

    sub("1-2", "기존 교권보호 체계: 기능은 있었지만 흩어져 있었다", "diagram")
    boxes = "".join(f'<div class="r-box"><h5>{x["org"]}</h5><div class="s">{x["role"]}</div></div>' for x in R["legacy"])
    html('<div class="r-box" style="border-style:dashed">'
         '<div class="r-box top"><h5>피해 교원</h5><div class="s">기관마다 직접 요청·재진술</div></div>'
         '<div class="r-down">↙ ↓ ↓ ↘ &nbsp;각각 따로 찾아감</div>'
         f'<div class="r-row">{boxes}</div><div class="r-warn">{R["legacy_gap"]}</div></div>')
    html(f'<div class="r-key"><b>핵심 정리</b> · {R["key_point"]}</div>')
    st.page_link("pages/5_실측_분석.py", label="실측 분석: 교권보호위원회 심의 건수 추세 보기", icon="📈")


# ── 2장 ──
def _timeline():
    """팀 슬라이드처럼 사건을 같은 간격으로 놓고 위아래로 번갈아 단다 (7월 중순에 사건이 몰려 날짜 축이면 겹친다).
    아래 띠가 단계(정책 구상 → 조직·인력 구성 → 현장 운영 → 제도화)를 묶는다."""
    rows = R["timeline"]
    n = len(rows)
    en = i18n.lang() == "en"   # 영어는 사건 이름을 먼저 옮기고 더 넓게 줄바꿈 (줄바꿈 뒤에는 사전에서 찾을 수 없다)
    label = (lambda x: viz_i18n.t(x)) if en else (lambda x: x)
    fig = go.Figure()
    fig.add_shape(type="line", x0=-.4, x1=n - .6, y0=0, y1=0, line=dict(color="rgba(128,128,128,.45)", width=2))
    for i, r in enumerate(rows):
        y = 1 if i % 2 == 0 else -1
        c = PHASE[r["phase"]]
        fig.add_shape(type="line", x0=i, x1=i, y0=0, y1=y * .45, line=dict(color=c, width=1.5))
        when = f'{r["date"].month}.{r["date"].day}' + (f'~{r["end"].day}' if r.get("end") else "")
        fig.add_annotation(x=i, y=y * .5, text=f"<b>{when}</b><br>{_wrap(label(r['label']), 16 if en else 9)}",
                           showarrow=False, yanchor="bottom" if y > 0 else "top", font=dict(size=13.5 if en else 15),
                           align="center", name="fixed")
    # 단계 띠
    phases: dict[str, list[int]] = {}
    for i, r in enumerate(rows):
        phases.setdefault(r["phase"], []).append(i)
    for ph, ix in phases.items():
        fig.add_shape(type="rect", x0=min(ix) - .45, x1=max(ix) + .45, y0=-2.25, y1=-2.05,
                      fillcolor=PHASE[ph], line=dict(width=0), layer="below")
        fig.add_annotation(x=(min(ix) + max(ix)) / 2, y=-2.3, text=f"<b>{ph}</b>", showarrow=False, yanchor="top",
                           font=dict(size=12, color=PHASE[ph]))
    fig.add_trace(go.Scatter(
        x=list(range(n)), y=[0] * n, mode="markers",
        marker=dict(size=13, color=[PHASE[r["phase"]] for r in rows], line=dict(color="white", width=2)),
        customdata=[[f'{r["date"]:%Y.%m.%d}', r["phase"], r["label"]] for r in rows],
        hovertemplate="%{customdata[0]}<br><b>%{customdata[1]}</b><br>%{customdata[2]}<extra></extra>"))
    _layout(fig, 500, margin=dict(l=10, r=10, t=10, b=10))
    fig.update_yaxes(visible=False, range=[-2.75, 2.15])
    fig.update_xaxes(visible=False, range=[-.95, n - .05])
    return fig


def _wrap(s: str, n: int) -> str:
    out, line = [], ""
    for w in s.split(" "):
        if line and len(line) + len(w) > n:
            out.append(line)
            line = w
        else:
            line = f"{line} {w}".strip()
    return "<br>".join(out + [line])


def _hbar(items: list[dict], colors: list[str], fmt, title: str, h=220):
    labels = [x["label"] for x in items][::-1]
    vals = [x["n"] for x in items][::-1]
    fig = go.Figure(go.Bar(
        x=vals, y=labels, orientation="h", marker=dict(color=colors[::-1], cornerradius=4),
        text=[fmt(v) for v in vals], textposition="outside", cliponaxis=False,
        hovertemplate="%{y}: %{x:,}<extra></extra>"))
    _layout(fig, h, title=dict(text=title, font=dict(size=14)), bargap=.35)
    fig.update_xaxes(range=[0, max(vals) * 1.25], showticklabels=False, showgrid=False)
    return fig


def _donut(c: dict):
    parts = c["parts"]
    tot = c["total"]
    fig = go.Figure(go.Pie(
        labels=[p["label"] for p in parts], values=[p["n"] for p in parts], hole=.62, sort=False,
        direction="clockwise", marker=dict(colors=[BLUE, TEAL, MUSTARD], line=dict(color="white", width=2)),
        texttemplate="<b>%{label}</b><br>%{value}명", textposition="inside", insidetextorientation="horizontal",
        textfont=dict(color="white", size=12),
        customdata=[p["note"] for p in parts],
        hovertemplate="%{label} %{value}명 (%{percent})<br>%{customdata}<extra></extra>"))
    fig.add_annotation(text=f"<b>{tot}명</b><br><span style='font-size:11px'>전체 전담관</span>",
                       showarrow=False, font=dict(size=18))
    _layout(fig, 290, title=dict(text="전담관 구성", font=dict(size=14)))
    fig.update_layout(margin=dict(l=10, r=10, t=40, b=10))
    return fig


def _regions(rg: dict) -> str:
    mx = max(a["n"] for a in rg["areas"])
    tot = sum(a["n"] for a in rg["areas"])
    q = "".join(f'<div class="q" style="grid-area:{a["pos"]}"><div class="l">{a["label"]}</div>'
                f'<div class="v">{a["n"]}명</div><div class="bar"><i style="width:{a["n"] / mx:.0%}"></i></div></div>'
                for a in rg["areas"])
    return (f'<div style="font-weight:700;font-size:.95rem;margin:0 0 8px">권역별 배치</div>'
            f'<div class="r-region">{q}<div class="c">총<b>{tot}명</b>경기도</div></div>')


def _process(base) -> str:
    a, b = (base or {}).get("A_distributed"), (base or {}).get("B_gyeonggi")
    hl = {"전담관 배정", "전문 지원 연계"}
    cells = []
    for i, p in enumerate(R["process"], 1):
        mt = ""
        if a is not None and b is not None:
            mt = '<div class="mt"><div style="opacity:.6">🧪 A → B</div>' + "".join(
                f'<div><span>{METRICS[m][0].split(" (")[0]}</span><b>{a[m].mean():.1f} → {b[m].mean():.1f}</b></div>'
                for m in p["metrics"]) + "</div>"
        cells.append(f'<div class="sp{" hl" if p["step"] in hl else ""}"><div class="no">{i:02d}</div>'
                     f'<div class="h">{p["step"]}</div><div class="d">{p["desc"]}</div>{mt}</div>')
    return '<div class="r-steps">' + "".join(cells) + "</div>"


def _structure() -> str:
    before = "".join(f'<div class="r-box"><h5>{x["org"]}</h5><div class="s">{x["role"]}</div></div>'
                     for x in R["legacy"])
    return ('<div class="r-org">'
            '<div><div class="r-sub" style="margin-top:0">개편 이전: 기능별 분산</div>'
            f'<div class="r-row two">{before}</div>'
            '<div class="r-warn">연결·조정 장치 없음 → 교사가 직접 오감</div></div>'
            '<div><div class="r-sub" style="margin-top:0">개편 이후: 총괄·조정 기능 추가</div>'
            '<div class="r-box top"><h5>교육감 직속 교권보호단</h5><div class="s">중대 사안 총괄 · 전담관 배정 · 지원체계 조정 (제6조)</div></div>'
            '<div class="r-down">↓</div>'
            '<div class="r-row"><div class="r-box mid"><h5>상근 전담관</h5><div class="s">주 담당 · 사안 관리</div></div>'
            '<div class="r-box mid"><h5>비상근 전담관</h5><div class="s">분야별 전문가 참여</div></div></div>'
            '<div class="r-down">↓ 사안별 연계</div>'
            '<div class="r-box"><h5>기존 전문기관 (그대로 유지)</h5><div class="s">지역교권보호위원회(심의·조치) · 지원센터 · 법률·상담기관 '
            '<br>※ 기존 기관의 법적 권한과 독립성은 유지</div></div></div></div>')


def _ordinance() -> str:
    groups: dict[str, list] = {}
    for o in R["ordinance"]:
        groups.setdefault(o["group"], []).append(o)
    cols = "".join(
        f'<div class="g"><h5>{g}</h5>' + "".join(
            f'<div class="a{" on" if o.get("toggle") else ""}"><b>{o["art"]}</b>{o["what"]}'
            + ('<span class="tg">시뮬레이터 조건</span>' if o.get("toggle") else "") + "</div>" for o in os_)
        + "</div>" for g, os_ in groups.items())
    return f'<div class="r-ord">{cols}</div>'


def _roles() -> str:
    rl = R["roles"]
    cls = {"●": "p", "○": "o", "✕": "x"}
    head = "<tr><th></th>" + "".join(f"<th>{c}</th>" for c in rl["columns"]) + "</tr>"
    body = "".join("<tr><td>" + r["org"] + "</td>" + "".join(
        f'<td class="{cls.get(v, "")}">{v}</td>' for v in r["v"]) + "</tr>" for r in rl["rows"])
    return (f'<table class="r-tbl">{head}{body}</table>'
            '<div class="r-leg" style="opacity:.75"><span style="--c:#1f63a8">● 주 역할</span>'
            '<span style="--c:#2a9d8f">○ 연계·보조</span><span style="--c:#c0392b">✕ 권한 없음 (제15조)</span></div>')


def chapter2(base: dict | None):
    chapter("2")
    sub("2-1", "추진 타임라인: 정책 구상 → 조직·인력 구성 → 현장 운영 → 제도화", "real")
    _chart(_timeline())

    sub("2-2", "조직구조 변화: 분산된 지원에서 총괄·조정 체계로", "diagram")
    html(_structure())
    st.caption("기관의 법적 권한을 옮긴 것이 아니라, 기존 전문기관을 사안별로 연결하는 조정 기능을 더한 구조입니다. "
               "공식 조직도나 부서 통폐합을 뜻하지 않습니다. 총괄기구가 모든 사안을 직접 처리하면 병목이 생길 수 있어 "
               "중앙의 조정과 지역의 현장 대응이 나뉘어야 합니다.")

    rc, cp, rg = R["recruit"], R["composition"], R["regions"]
    sub("2-3", "인력구조 변화: 교권보호전담관 300명")
    c1, c2, c3 = st.columns(3)
    with c1:
        _chart(_hbar(rc["bars"], [SLATE, MUSTARD, TEAL], lambda v: f"{v:,}명", "모집 규모와 지원자 수"))
        html(SRC_TAG[rc["source"]] + f'<span class="h-note">{_cite(rc)} · 경쟁률 약 36 대 1 (1,823 ÷ 50 = 36.5)</span>')
    with c2:
        _chart(_donut(cp))
        html(SRC_TAG[cp["source"]] + f'<span class="h-note">{_cite(cp)}</span>')
    with c3:
        html(_regions(rg))
        html(SRC_TAG[rg["source"]] + f'<span class="h-note">{_cite(rg)} · 행정구역 지도가 아닌 권역 규모 비교</span>')
    sl = staffing_load()
    if sl:
        html('<div class="h-grid sm" style="margin-top:10px">' + "".join(
            f'<div class="h-card h-stat"><div class="label">{lb}</div><div class="val">{v}</div><div class="from">{fr}</div></div>'
            for lb, v, fr in [
                ("경기 교원 (유·초·중·고·특수, 2025.4.1.)", f'{sl["teachers"]:,}명', f'학교·유치원 {sl["schools"]:,}곳 · 교육지원청 {sl["offices"]}곳'),
                ("전담관 1명당 교원", f'{sl["teachers_per"]:,.0f}명', f'교원 {sl["teachers"]:,} ÷ 전담관 {sl["officers"]}'),
                ("전담관 1명당 학교·유치원", f'{sl["schools_per"]:.1f}곳', f'학교 {sl["schools"]:,} ÷ 전담관 {sl["officers"]}'),
            ]) + "</div>")
        html(SRC_TAG["real"] + '<span class="h-note">원자료 전처리: 경기도교육청 「행정구역별 학제별 학급·학생·교원」(2025.4.1., '
             '공공데이터포털)을 교육지원청 25곳으로 집계해 합산했습니다. 보도에 교육지원청별 권역 대응표가 없어 권역별로는 나누지 않았습니다.</span>')
    st.caption(cp["caution"])

    sub("2-4", "업무처리 변화: 피해 교원 중심의 사안별 지원 프로세스", "diagram")
    html(_process(base))
    html(f'<div class="r-warn" style="text-align:left">{R["process_note"]}</div>')
    html('<span class="h-tag sim">🧪 가상 데이터</span><span class="h-note">각 단계 아래 수치는 기본 설정 시뮬레이션의 '
         "사안당 평균입니다 (A 분산 구조 → B 교권보호단). 실제 운영 통계가 아닙니다.</span>")

    it = R["intake"]
    sub("2-4", f"초기 접수 사안 {it['total']}건 ({it['asof']} 기준)", it["source"])
    _chart(_hbar(it["types"], [BLUE, MUSTARD, TEAL],
                 lambda v: f"{v}건 ({v / it['total']:.1%})", "유형별 접수 건수", h=210))
    ir = intake_rate()
    if ir.get("kbw_year"):
        html('<div class="h-grid sm" style="margin-top:4px">' + "".join(
            f'<div class="h-card h-stat"><div class="label">{lb}</div><div class="val">{v}</div><div class="from">{fr}</div></div>'
            for lb, v, fr in [
                ("교권보호단 접수", f'하루 {ir["per_day"]:.1f}건', f'{it["total"]}건 ÷ {ir["days"]}일 (8.24 현장 투입 ~ {it["asof"]})'),
                ("2024 경기 지역교권보호위원회 심의", f'하루 {ir["kbw_per_day"]:.1f}건',
                 f'연 {ir["kbw_year"]:,}건 ÷ 365일 → 같은 {ir["days"]}일이면 약 {ir["kbw_same_days"]:.0f}건'),
            ]) + "</div>")
        html(SRC_TAG["real"] + '<span class="h-note">교보위 건수는 실측 자료(config/measured.yaml, 17개 시·도교육청 제출 2024년 현황)에서 '
             "가져왔습니다. 교보위는 심의 건수, 교권보호단은 지원 접수 건수라 범위가 다릅니다. 같은 기간 위원회 심의 규모보다 많은 사안이 "
             "전담관에게 들어왔다는 정도로만 읽어 주세요.</span>")
    html(f'<div class="h-note">{it["caution"]} {it["conflict"]} 출처: {_cite(it)}.</div>')

    sub("2-5", "조례를 통한 공식화: 「경기도교육청 교권보호전담관 운영 조례」 (2026.10.7 시행)", "real")
    html(_ordinance())
    st.caption("주황 테두리 조항(제6·17·25조)은 시뮬레이션에서 켜고 끈 조건입니다. 4장 결론의 실효성 조건과 이어집니다.")

    sub("2-6", "기존 기관과의 역할 구분", "real")
    html(_roles())
    st.caption(R["roles"]["note"])

    sub("2-7", "종합: 세 가지 변화")
    html('<div class="h-grid">' + "".join(
        f'<div class="h-card h-cond"><div class="num">{i}</div><div><h4>{s["title"]}</h4><p>{s["text"]}</p></div></div>'
        for i, s in enumerate(R["summary3"], 1)) + "</div>")


# ── 3장 ──
def environment():
    e = R["environment"]
    box = lambda x, c: (f'<div class="r-box" style="border-top:4px solid {c}"><h5>{x["title"]}</h5>'
                        f'<div class="s">{x["def"]}</div><ul>{"".join(f"<li>{i}</li>" for i in x["items"])}</ul>'
                        f'<div class="ef">→ {x["effect"]}</div></div>')
    html('<div class="r-env">' + box(e["general"], BLUE) + '<div class="ar">+</div>' + box(e["task"], TEAL)
         + '<div class="ar">→</div><div class="r-box top" style="display:flex;flex-direction:column;justify-content:center">'
         '<h5>경기도교육청</h5><div class="s">기존 교권보호 체계 재검토 → 새로운 조직적 대응 필요성 증가</div></div></div>')


def ipof(base: dict | None):
    a, b = (base or {}).get("A_distributed"), (base or {}).get("B_gyeonggi")
    vals = {}
    if a is not None and b is not None:
        f = lambda m, d=1: f"{a[m].mean():.{d}f} → {b[m].mean():.{d}f}"
        vals = {"전환": f"조정 메시지 {f('coordination')} · 인수인계 {f('handoffs')}",
                "산출": f"종결 {f('closure_days')}일 · 첫 응답 {f('first_response_h')}시간",
                "환류": f"접촉 기관 {f('contacts')}곳 · 반복 진술 {f('repeats')}번"}
    colors = [BLUE, TEAL, MUSTARD, SLATE]
    cells = "<div class='ar'>→</div>".join(
        f'<div class="r-box" style="--c:{c}"><h5>{s["stage"]}<span class="en">{s["en"]}</span></h5>'
        f'<ul>{"".join(f"<li>{i}</li>" for i in s["items"])}</ul>'
        f'<div class="sim">🧪 시뮬레이션: {s["sim"]}' + (f'<br><b>A → B: {vals[s["stage"]]}</b>' if s["stage"] in vals else "")
        + "</div></div>" for s, c in zip(R["ipof"], colors))
    html(f'<div class="r-ipo">{cells}</div>'
         f'<div class="r-back">↺ <b>환류 → 투입</b> · {R["growth_feedback"]}</div>')


def chandler(base: dict | None):
    a, b = (base or {}).get("A_distributed"), (base or {}).get("B_gyeonggi")
    head = ('<div class="hd">새로운 전략</div><div></div><div class="hd">관리 문제</div><div></div>'
            '<div class="hd">구조 변화</div><div class="hd">🧪 관리 문제 지표 (A → B)</div>')
    rows = ""
    for r in R["chandler"]:
        m = r["metric"]
        if a is not None and b is not None:
            va, vb = a[m].mean(), b[m].mean()
            ch = (vb - va) / va * 100 if va else 0
            tag = f'<span class="{"dn" if ch <= 0 else "up"}">{ch:+.0f}%</span>'
            mv = f'{METRICS[m][0].split(" (")[0]}<b>{va:.1f} → {vb:.1f} {tag}</b>'
        else:
            mv = METRICS[m][0]
        rows += (f'<div class="c s">{r["strategy"]}</div><div class="ar">→</div><div class="c p">{r["problem"]}</div>'
                 f'<div class="ar">→</div><div class="c t">{r["structure"]}</div><div class="m">{mv}</div>')
    html(f'<div class="r-ch3">{head}{rows}</div>')
    html('<div class="r-leg" style="margin-top:10px">' + "".join(
        f'<span style="--c:#2a9d8f">{x}</span>' for x in R["chandler_benefits"]) + "</div>")


def chapter3_tail(base: dict | None):
    """3장 중 개방체계 모형·Chandler·종합 (기존 이론 틀 카드 뒤에 붙는다)."""
    sub("3-2", "개방체계이론 (1): 일반환경과 과업환경", "diagram")
    environment()
    sub("3-2", "개방체계이론 (2): 투입 → 전환 → 산출 → 환류", "diagram")
    ipof(base)
    st.caption("각 단계 아래 주황 칸은 시뮬레이터에서 그 단계를 보여 주는 값입니다 (기본 설정, A 분산 구조 → B 교권보호단, 가상 데이터).")
    sub("3-3", "Chandler: 구조는 전략을 따른다 (Strategy and Structure, 1962)", "diagram")
    chandler(base)
    st.caption("오른쪽 칸은 각 관리 문제가 구조 변화 뒤 줄었는지 시뮬레이션으로 본 값입니다 (가상 데이터). 줄었다면 "
               "전략과 구조의 적합성(Strategic Fit)이 높아졌다고 읽습니다.")
    sub("3-4", "두 이론의 종합")
    html(f'<div class="r-key"><b>종합</b> · {R["synthesis"]}</div>'
         f'<div class="r-key" style="border-left-color:#d08a1e;background:rgba(208,138,30,.08)">'
         f'<b style="color:#9a6410">4장으로</b> · {R["bridge"]}</div>')
