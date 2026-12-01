import json

import pandas as pd
import streamlit as st

import fresh  # noqa: E402  새 배포 뒤 낡은 모듈을 먼저 다시 읽는다 (common·sim 을 불러오기 전에)

fresh.ensure()
from common import data_label, llm_badge, retriever, scenario_kind, scenarios
from agents import llm as agent_llm
from agents.llm import llm_enabled, minor_model_name, model_name, reset_stats, stats_summary
from agents.roles import STRUCTURES
from agents import digest, drama_en, drama_styles, eta, relmap, saved
import i18n  # noqa: E402  인물관계도는 언어별 글자·폭으로 직접 그린다 (API 번역을 거치지 않음)
from agents.drama import adapt, build_script, script_text
from agents.runner import DEFAULT_TURNS, MAX_TURNS, run_agents
from sim import insights

st.set_page_config(page_title="에이전트 시뮬레이션", page_icon="🏫", layout="wide")
llm_badge()
st.title("에이전트 시뮬레이션")
st.markdown("같은 사건을 **기존 분산 구조**와 **교권보호단**에 넣고, 인물들이 **각자 성격대로** 움직이게 해 봤어요. "
            "그때마다 컴플라이언스 에이전트가 법령·조례를 펼쳐 보고 *이게 실제로 가능한 일인지* 판정합니다.")
st.caption("궁금한 건 하나예요. 이론 3장(개방체계·Chandler)이 말하는 '기존 구조 → 새 구조' 전환이 실제 사건 흐름에서도 "
           "차이를 만들까? 선생님이 덜 뛰어다니고, 놓치는 절차가 줄고, 법 테두리 안에서 움직일까? (H6) "
           "드라마식 교권보호국(가상)은 참고용으로 골라 볼 수 있어요.")

if llm_enabled():
    st.success(f"Claude 에이전트 모드 (주연·심사 {model_name()}, 조연 {minor_model_name()}). "
               "행위자는 차례마다, 컴플라이언스는 규칙으로 판정이 안 되는 행동만 Claude를 부릅니다. "
               "'지켜본다'로 대기한 조연은 새 요청이 오거나 상황이 바뀔 때까지 다시 묻지 않습니다. "
               "두 구조는 동시에 돌고, 고정된 지침·사안은 프롬프트 캐시로 다시 읽습니다.")
else:
    st.warning("ANTHROPIC_API_KEY가 없어 **오프라인 예시 모드**로 돕니다. 행위자는 정해진 예시 스크립트를 따르고, "
               "컴플라이언스는 몇 가지 규칙으로만 판정합니다. 실제 에이전트 판단을 보려면 키를 넣어 주세요.")

n_unchecked = sum(d.needs_check for d in retriever().docs if d.source_type in ("ordinance", "law"))
if n_unchecked:
    st.info(f"법령·조례 조문 {n_unchecked}개가 원문도 원문 링크도 없는 팀 요약입니다. 이 조문에 기댄 판정은 '근거 불충분'으로 "
            "나오기 쉽습니다. LAW_OC를 넣고 `python -m collector.pipeline`을 돌리면 원문으로 판정합니다.")

sc = scenarios()
c1, c2, c3 = st.columns([2, 2, 1])
pick = c1.selectbox("시나리오", range(len(sc)), format_func=lambda i: sc[i]["name"])
keys = c2.multiselect("조직 구조", ["distributed", "integrated", "drama"], default=["distributed", "integrated"],
                      format_func=lambda k: STRUCTURES[k].name)
max_turns = c3.slider("최대 행동 수", 6, MAX_TURNS, DEFAULT_TURNS, help="한 구조에서 행동은 최대 25회예요.")
spec = sc[pick]
st.caption(spec.get("description", ""))
data_label("agent", scenario_kind(spec) + " 인물의 대사·행동은 에이전트가 지어낸 가상 장면이고, 허용·차단 판정만 실제 법령·조례를 인용합니다.")

@st.cache_resource(max_entries=32, show_spinner=False)
def saved_result(spec_: dict, mtime: float):
    """미리 저장해 둔 결과 (data/agent_runs, python -m agents.precompute로 만든다). 없으면 None.
    파일을 새로 만들면 수정 시각이 바뀌어 다시 읽는다."""
    return saved.load(spec_, retriever())


@st.cache_resource(max_entries=32, show_spinner=False)
def cached_run(spec_: dict, k: str, turns: int, llm: bool):
    """같은 시나리오·구조·행동 수로 다시 실행하면 저장된 결과를 바로 쓴다."""
    return run_agents(spec_, k, retriever(), turns)


_sp = saved.path_for(spec)
stored = saved_result(spec, _sp.stat().st_mtime if _sp.exists() else 0.0)
live = st.session_state.get("agent_live")
if live and live["scenario"] != spec["name"]:
    live = None   # 다른 시나리오로 바꾸면 그 시나리오의 저장 결과를 보여 준다

if llm_enabled() and keys and not stored:
    est = eta.estimate(max_turns)
    basis = (f"이 서버의 최근 실행 {est['runs']}번을 잰 값 기준" if est["measured"]
             else f"아직 잰 기록이 없어 호출 1회 {eta.DEFAULT_CALL_SEC:.0f}초로 가정한 값")
    st.info(f"⏳ 예상 대기 시간 **약 {eta.fmt(est['seconds'])}** · Claude 호출 최대 약 {est['calls']}회 "
            f"({len(keys)}개 구조는 동시에 돌아서 구조 수만큼 늘지 않아요). {basis}이고, 사안이 일찍 종결되면 더 빨리 끝나요. "
            "같은 조건으로 다시 실행하면 저장된 결과를 바로 보여 줘요.")

b_run, b_back = st.columns([1, 3])
if b_run.button("새로 실행" if stored else "실행", type="primary" if not stored else "secondary", disabled=not keys,
                help="Claude로 지금 다시 돌려요. 저장된 결과는 그대로 남아요." if stored else None):
    # 구조끼리는 서로 독립이라 동시에 돌린다 (Claude 모드에서 대기 시간이 구조 수만큼 늘지 않게)
    from concurrent.futures import ThreadPoolExecutor, wait
    import time
    reset_stats()
    est = eta.estimate(max_turns)
    t0 = time.perf_counter()
    bar = st.progress(0.0, text=f"{len(keys)}개 구조를 동시에 실행 중... 예상 약 {eta.fmt(est['seconds'])}")
    with ThreadPoolExecutor(len(keys)) as ex:
        futs = {k: ex.submit(cached_run, spec, k, max_turns, llm_enabled()) for k in keys}
        while wait(list(futs.values()), timeout=0.5).not_done:
            el = time.perf_counter() - t0
            done = len(agent_llm.STATS)
            left = est["seconds"] - el
            left_txt = f"남은 시간 약 {eta.fmt(left)}" if left > 1 else "거의 다 됐어요"
            bar.progress(min(el / est["seconds"], 0.99) if est["seconds"] else 0.99,
                         text=f"실행 중 · Claude 호출 {done}/{est['calls']}회 · {eta.fmt(el)} 지남 · {left_txt}")
        live = {"scenario": spec["name"], "runs": {k: f.result() for k, f in futs.items()}}
        st.session_state["agent_live"] = live
    bar.empty()
    elapsed = time.perf_counter() - t0
    st.session_state["agent_speed"] = {"전체(초)": round(elapsed, 1), **stats_summary()}
    eta.record(max_turns, elapsed, st.session_state["agent_speed"].get("호출 수", 0))

if live and stored and b_back.button("저장된 결과로 돌아가기"):
    st.session_state.pop("agent_live", None)
    st.rerun()

if live and (sp := st.session_state.get("agent_speed")) and sp.get("호출 수"):
    st.caption(f"⏱️ 이번 실행: 전체 {sp['전체(초)']}초 · Claude 호출 {sp['호출 수']}회 · 1회 평균 {sp['평균(초)']}초 "
               f"(중앙값 {sp['중앙값(초)']}초, 최대 {sp['최대(초)']}초) · 프롬프트 캐시 적중 {sp['캐시 적중률']:.0%}")

if live:
    runs = live["runs"]
elif stored:
    runs = {k: r for k, r in stored.runs.items() if k in keys} or stored.runs
    if missing := [k for k in keys if k not in stored.runs]:
        st.info("저장된 결과에 " + ", ".join(STRUCTURES[k].name for k in missing) + "이(가) 없어요. "
                "'새로 실행'을 누르거나 `python -m agents.precompute`로 다시 저장하면 함께 비교할 수 있어요.")
    m = stored.meta
    made = (m.get("created_at") or "")[:10]
    by = "오프라인 예시" if m.get("model") == "offline" else f"Claude {m.get('model', '')}"
    if i18n.lang() == "en":
        by = "offline example" if m.get("model") == "offline" else f"Claude {m.get('model', '')}"
        st.success(f"📦 Saved result, shown instantly ({made} · {by} · up to {stored.max_turns} actions). "
                   "Press 'Run again' to run it live with Claude now.", icon="⚡")
    else:
        st.success(f"📦 미리 저장해 둔 결과예요 ({made} · {by} · 최대 행동 {stored.max_turns}회). "
                   "지금 Claude로 다시 돌려 보려면 '새로 실행'을 누르세요.", icon="⚡")
else:
    runs = {}

# ── 인물관계도 ──
st.subheader("🗺️ 한눈에 보는 인물관계도")
map_keys = list(runs) or keys
if runs:
    st.caption("동그라미 위 숫자는 이번 실행에서 그 인물이 움직인 횟수예요. 흐린 인물은 한 번도 나서지 않았어요. 점선 동그라미의 학생들은 사건 속 인물로, 에이전트로 움직이지는 않아요.")
else:
    st.caption("실행하면 인물마다 몇 번 움직였는지 함께 표시돼요.")
_lang = i18n.lang()
st.markdown(relmap.legend_html(_lang), unsafe_allow_html=True)
if map_keys:
    for tab, k in zip(st.tabs([STRUCTURES[k].name for k in map_keys]), map_keys):
        with tab:
            st.markdown(f"**{relmap.note(k, _lang)}**")
            st.markdown(relmap.svg(k, runs.get(k), lang=_lang), unsafe_allow_html=True)
            if k in runs:
                st.caption(digest.bottom_line(runs[k]))

if not runs:
    st.stop()

# ── 이론과의 대응 ──
st.subheader("🔍 이론이 예측한 대로 됐을까?")
data_label("agent", "가상 장면을 판정한 횟수예요. 실제 사건 통계가 아닙니다.")
rows = digest.theory_rows(runs)
if rows and all(r["판정"] == "부합" for r in rows):
    st.success(digest.takeaway(rows), icon="💡")
else:
    st.info(digest.takeaway(rows), icon="💡")
if rows:
    rcols = st.columns(len(rows))
    for col, r in zip(rcols, rows):
        with col, st.container(border=True):
            st.markdown(f"**{r['q']}**")
            st.markdown(f"{r['say']}")
            st.markdown(f"**{digest.VERDICT_TEXT.get(r['판정'], r['판정'])}**")
            st.caption(f"{r['가설']} · {r['이론']}  \n예측: {r['예측']}")

# ── 대본: 실행하면 바로 보인다 (실행 전에는 위 st.stop()에서 멈춰 나오지 않음) ──
st.divider()
st.subheader("🎬 대본")
dk = st.selectbox("구조", list(runs), format_func=lambda k: STRUCTURES[k].name) if len(runs) > 1 else next(iter(runs))
run = runs[dk]
sc_ = build_script(run, spec["name"])
if i18n.lang() == "en":
    # 줄마다 따로 기계 번역하지 않고, 대본 전체를 한 번에 영어로 옮긴다 (이름·자막은 사전, 지문·대사는 Claude 한 번).
    # 고를 수 있는 구조를 모두 동시에 옮겨 두어 구조를 바꿔도 바로 나온다.
    with st.spinner("대본을 영어로 옮기는 중..."):
        sc_ = drama_en.english_many({k: build_script(r, spec["name"]) for k, r in runs.items()},
                                    translate=i18n.translate_many if i18n.api_key() else None)[dk]
text = script_text(sc_)
data_label("agent", "대본 전체가 가상 장면입니다. 실존 인물·실제 사건 기록이 아닙니다.")
st.html(drama_styles.html(sc_, "webtoon"))
b1, b2 = st.columns(2)
b1.download_button("대본 내려받기 (.txt)", text, file_name=f"drama_{dk}{'_en' if sc_.lang == 'en' else ''}.txt", width="stretch")
if b2.button("Claude로 각색하기", disabled=not llm_enabled(), width="stretch",
             help=None if llm_enabled() else "ANTHROPIC_API_KEY가 있어야 합니다"):
    with st.spinner("각색 중..."):
        out, ok = adapt(text, i18n.lang())
    st.session_state[f"adapted-{dk}-{sc_.lang}"] = out if ok else "각색에 실패했습니다. 잠시 뒤 다시 시도해 주세요."
if st.session_state.get(f"adapted-{dk}-{sc_.lang}"):
    st.markdown(st.session_state[f"adapted-{dk}-{sc_.lang}"])

# ── 판정 로그: 행동별 판정과 구조별 수치를 한 화면에. 켰을 때만 그린다 (요소 수를 줄여 화면을 가볍게) ──
st.divider()
if not st.toggle("📜 판정 로그 자세히 보기", value=False):
    st.stop()
docs = {d.id: d for d in retriever().docs}
st.markdown("**행동별 판정** (위 대본에서 고른 구조)")
rows = []
for t in run.turns:
    a, v = t.review.action, t.review.verdict
    rows.append({"#": t.n, "인물": t.actor, "행동": a.intent, "판정": v.decision, "분류": v.category,
                 "이유": "" if v.decision == "허용" and v.category == "적법" else v.reason,
                 "근거": ", ".join(docs[c].title for c in v.cited_ids if c in docs)})
st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
st.download_button("로그 JSON 내려받기", json.dumps(run.to_dict(), ensure_ascii=False, indent=2),
                   file_name=f"agent_run_{dk}.json", mime="application/json")
st.markdown("**구조별 판정 수치**")
summary = {STRUCTURES[k].name: {m: ("예" if v is True else "아니오" if v is False else v) for m, v in r.metrics.items()}
           for k, r in runs.items()}
st.dataframe(pd.DataFrame(summary).astype(str), width="stretch")
st.markdown("\n".join(f"- {x}" for x in insights.agent_runs({STRUCTURES[k].name: r.metrics for k, r in runs.items()})))
