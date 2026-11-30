"""모든 페이지에 같은 읽기 편한 화면을 입힌다.

.streamlit/config.toml 이 기본 글자 크기(20px)와 색을 정하고, 여기서는 그 위에
줄 간격·여백·캡션·사이드바·탭 글자와 Plotly 차트 글자 크기를 맞춘다.
common.py 를 불러오면 install()이 st.set_page_config 를 감싸, 페이지마다 CSS가 한 번 들어간다.
"""
from __future__ import annotations

import functools

import streamlit as st
from streamlit.delta_generator import DeltaGenerator

CSS = """
<style>
/* 본문: 줄 간격과 문단 간격을 넉넉하게 */
.stApp {-webkit-font-smoothing: antialiased;}
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li {line-height: 1.75;}
[data-testid="stMarkdownContainer"] li {margin: .2rem 0;}
.block-container {padding-top: 3rem; padding-bottom: 6rem; padding-left: 3rem; padding-right: 3rem;}
@media (max-width: 720px) {.block-container {padding-left: 1rem; padding-right: 1rem;}}
h1 {letter-spacing: -.01em; line-height: 1.25 !important;}
h2, h3 {margin-top: 1.4rem !important; line-height: 1.35 !important;}
.stApp h1, .stApp h2, .stApp h3, .stApp h4 {word-break: keep-all;}
[data-testid="stMarkdownContainer"], [data-testid="stCaptionContainer"] {word-break: keep-all; overflow-wrap: anywhere;}

/* 캡션: 흐리고 작던 회색 글씨를 더 크고 진하게 */
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {
  font-size: .97rem !important; line-height: 1.65 !important; color: #4a5160 !important;}

/* 알림 상자·탭·위젯 라벨 */
[data-testid="stAlert"] p {line-height: 1.7;}
.stTabs [data-baseweb="tab-list"] {gap: .4rem;}
.stTabs [data-baseweb="tab"] {padding: .55rem .9rem; height: auto;}
.stTabs [data-baseweb="tab"] p {font-size: 1.05rem; font-weight: 600;}
[data-testid="stWidgetLabel"] p {font-size: 1rem; font-weight: 600;}
[data-testid="stExpander"] summary p {font-size: 1.02rem; font-weight: 600;}

/* 사이드바: 메뉴 글자를 키우고 현재 페이지를 또렷하게 */
[data-testid="stSidebarNav"] a {padding: .45rem .7rem;}
[data-testid="stSidebarNav"] a span {font-size: 1.1rem !important; color: #2a3140;}
[data-testid="stSidebarNav"] a[aria-current="page"] span {font-weight: 700; color: #1f63a8;}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {font-size: .98rem;}

/* 표 아래쪽 여백 */
[data-testid="stDataFrame"], [data-testid="stTable"] {margin-bottom: .4rem;}
</style>
"""

# 차트 글자 크기 하한 (px). 빔프로젝터로 뒤에서 봐도 읽히는 크기.
BASE, TICK, LEGEND, TITLE, NOTE = 18, 16, 17, 22, 16


def _at_least(cur, n):
    return n if cur is None or cur < n else cur


def readable(fig):
    """Plotly 그림의 글자를 하한 이상으로 키운다. 이미 더 크게 정한 값은 그대로 둔다."""
    if not hasattr(fig, "update_layout"):
        return fig
    L = fig.layout
    fig.update_layout(font_size=_at_least(L.font.size, BASE),
                      legend_font_size=_at_least(L.legend.font.size, LEGEND),
                      hoverlabel_font_size=_at_least(L.hoverlabel.font.size, 17))
    if L.title.text:
        fig.update_layout(title_font_size=_at_least(L.title.font.size, TITLE))
    for name in list(L):
        if name.startswith(("xaxis", "yaxis")) and L[name] is not None:
            ax = L[name]
            ax.tickfont.size = _at_least(ax.tickfont.size, TICK)
            ax.title.font.size = _at_least(ax.title.font.size, BASE)
    for a in L.annotations or ():
        if a.name != "fixed":   # 자리가 빠듯해 크기를 직접 맞춘 주석은 그대로 둔다
            a.font.size = _at_least(a.font.size, NOTE)
    for t in fig.data:
        tf = getattr(t, "textfont", None)
        if tf is not None and tf.size is not None and not isinstance(tf.size, (tuple, list)):
            tf.size = _at_least(tf.size, 15)
    return fig


def _wrap_chart(fn):
    @functools.wraps(fn)
    def inner(*a, **k):
        a = list(a)
        # DeltaGenerator.plotly_chart(self, fig, ...) 와 st.plotly_chart(fig, ...) 둘 다 받는다
        i = 1 if a and isinstance(a[0], DeltaGenerator) else 0
        if len(a) > i:
            a[i] = readable(a[i])
        elif "figure_or_data" in k:
            k["figure_or_data"] = readable(k["figure_or_data"])
        return fn(*a, **k)
    inner._theme = True
    return inner


def apply():
    st.markdown(CSS, unsafe_allow_html=True)


def install():
    if getattr(st.set_page_config, "_theme", False):
        return
    DeltaGenerator.plotly_chart = _wrap_chart(DeltaGenerator.plotly_chart)
    st.plotly_chart = _wrap_chart(st.plotly_chart)
    orig = st.set_page_config

    @functools.wraps(orig)
    def page_config(*a, **k):
        r = orig(*a, **k)
        apply()
        return r
    page_config._theme = True
    st.set_page_config = page_config
