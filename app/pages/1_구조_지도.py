import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import fresh  # noqa: E402  새 배포 뒤 낡은 모듈을 먼저 다시 읽는다 (common 을 불러오기 전에)

fresh.ensure()
from common import data_label, llm_badge, schools_enriched  # noqa: E402
from geo.gyeonggi import LEVELS  # noqa: E402
from geo.regions import REGIONS  # noqa: E402
from geo.regions import module as region_module  # noqa: E402

st.set_page_config(page_title="구조 지도", page_icon="🏫", layout="wide")
llm_badge()
st.title("구조 지도")
st.caption("학교 위치와 관할 교육지원청, 교육부에서 학교까지 이어지는 감독 구조를 지도와 도표로 봅니다. "
           "경기는 교권보호단(B), 인천은 인천형(C) 구조의 지역입니다.")

R = st.segmented_control("지역", list(REGIONS), default="경기", key="map_region") or "경기"
geo = region_module(R)
sch = schools_enriched(R)

# 교육지원청별 관할 학교 수 (실측 학교 위치 데이터)
odf = pd.DataFrame([{"office": o.key, "name": o.name, "lat": o.lat, "lon": o.lon} for o in geo.OFFICES])
if not sch.empty:
    cnt = sch.groupby(["office", "level"]).size().unstack(fill_value=0)
    cnt = cnt[[lv for lv in LEVELS if lv in cnt.columns]]
    cnt["합계"] = cnt.sum(axis=1)
    odf = odf.merge(cnt, left_on="office", right_index=True, how="left").fillna(0)
else:
    odf["합계"] = 0

m1, m2 = st.columns([3, 2])
with m1:
    st.subheader(f"{R} 학교와 교육지원청")
    st.caption(f"{R} 초·중·고 {len(sch):,}곳과 교육지원청 {len(geo.OFFICES)}곳입니다. 사안은 학교 관할 교육지원청의 "
               "지역교권보호위원회로 넘어갑니다. 교육지원청 원 크기는 관할 학교 수입니다.")
    fig = go.Figure()
    if not sch.empty and st.toggle("학교 표시", True):
        hover = sch["name"] + " (" + sch["level"] + ")"
        if "phone" in sch:
            hover = hover + "<br>" + sch["phone"].fillna("")
        fig.add_trace(go.Scattermap(lat=sch["lat"], lon=sch["lon"], mode="markers", name="학교",
                                    marker=dict(size=4, color="#2a6fdb", opacity=0.35),
                                    hovertext=hover, hoverinfo="text"))
    size = 12 + 30 * odf["합계"] / max(1, odf["합계"].max())
    fig.add_trace(go.Scattermap(
        lat=odf["lat"], lon=odf["lon"], mode="markers+text", name="교육지원청", text=odf["office"],
        textposition="top center", marker=dict(size=size, color="#d9480f", opacity=0.7),
        hovertext=[f"{r.name}<br>관할 학교 {int(r.합계)}곳" for r in odf.itertuples()], hoverinfo="text"))
    MAP = geo.MAP_VIEW
    fig.update_layout(height=560, margin=dict(l=0, r=0, t=0, b=0), showlegend=False,
                      map=dict(style="carto-positron", zoom=MAP["zoom"], center=MAP["center"]))
    data_label("real", "학교 위치는 전국초중등학교위치표준데이터, 교육지원청 위치는 " +
               ("시청 부근 대략 위치입니다." if R == "경기" else "관할 학교 좌표의 중앙값입니다."))
    st.plotly_chart(fig, width="stretch")
with m2:
    st.subheader("교육지원청별 관할 학교")
    data_label("real", "학교 위치 데이터에서 센 학교 수입니다.")
    tbl = (odf.drop(columns=["lat", "lon", "name"]).set_index("office").astype(int)
           .sort_values("합계", ascending=False).rename_axis("교육지원청"))
    if R == "인천":
        tbl.insert(0, "관할 구·군", [geo.JURISDICTION.get(k, "") for k in tbl.index])
    st.dataframe(tbl, width="stretch", height=520 if len(tbl) > 10 else "auto")

st.subheader(f"감독 구조: 교육부 → {R} 교육청 → 교육지원청 → 위원회·학교")
h = geo.hierarchy(sch)
data_label("real", "학교 수는 실측(학교 위치 데이터)이고, 감독 관계는 법령·조직도를 바탕으로 정리했습니다."
           + ("" if R == "경기" else " 인천 조직 인원은 인천광역시교육청 '교육활동보호담당관 구성현황'(2026.6.30.) 원문입니다."))
st.plotly_chart(px.sunburst(h, ids="id", parents="parent", names="label", values="value",
                            hover_data={"role": True}, height=620, maxdepth=3), width="stretch")
st.caption("가운데를 누르면 한 단계씩 펼쳐집니다. " +
           ("지역교권보호위원회를 교육지원청에 두는 부분은 교원지위법 원문 확인이 필요합니다." if R == "경기" else
            "관할 구는 2026.7. 인천 행정체제 개편 후 이름입니다."))
