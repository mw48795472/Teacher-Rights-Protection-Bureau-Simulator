"""차트·표 안 글자(축 제목, 범례, 계열 이름, 주석, 막대 이름, 열 이름)의 영어 번역.

화면 문장은 i18n.py가 Google 번역 API로 옮기지만, plotly 그림과 표는 그 경로를 타지 않는다.
여기서는 config/viz_en.yaml에 미리 적어 둔 번역(하드코딩)을 먼저 쓰고, 사전에 없는 한국어만 API로 넘긴다.

- t(s): 한 문자열. 사전 → HTML 태그 사이 조각별 사전 → 긴 표현부터 부분 치환·단위 규칙 → (한국어가 남으면) API
- fig(f): plotly Figure 안의 글자를 모두 t()로 바꾼 복사본
- frame(df): 열 이름·인덱스는 t(), 칸 값은 사전에 있는 것만 바꾼 복사본
API 키가 없어도 사전에 있는 글자는 영어로 나온다.
"""
from __future__ import annotations

import copy
import functools
import re
from pathlib import Path

import yaml

HANGUL = re.compile(r"[가-힣]")
TAG = re.compile(r"(<[^>]+>|%\{[^}]*\})")
PATH = Path(__file__).resolve().parent.parent / "config" / "viz_en.yaml"
UI_PATH = PATH.with_name("ui_en.yaml")   # 화면 문장 (정확히 같을 때만 쓴다)

# 숫자 뒤 단위 (사전 부분 치환 뒤에도 남은 것)
UNITS = [
    (re.compile(r"(\d[\d,.]*|\})\s*명"), r"\1 people"), (re.compile(r"(\d[\d,.]*|\})\s*건"), r"\1 cases"),
    (re.compile(r"(\d[\d,.]*|\})\s*곳"), r"\1 sites"), (re.compile(r"(\d[\d,.]*|\})\s*근무일"), r"\1 workdays"),
    (re.compile(r"(\d[\d,.]*|\})\s*일"), r"\1 days"), (re.compile(r"(\d[\d,.]*|\})\s*시간"), r"\1 h"),
    (re.compile(r"(\d[\d,.]*|\})\s*번"), r"\1 times"), (re.compile(r"(\d[\d,.]*|\})\s*회"), r"\1 times"),
    (re.compile(r"(\d{4})\s*학년도"), r"SY\1"), (re.compile(r"(\d{4})\s*년"), r"\1"),
    (re.compile(r"(\d{1,2})\s*월"), r"M\1"), (re.compile(r"(\d[\d,.]*)\s*개"), r"\1"),
    (re.compile(r"(\d[\d,.]*)\s*배"), r"\1x"), (re.compile(r"(\d[\d,.]*)\s*조"), r"\1 tn"),
    (re.compile(r"(\d[\d,.]*)\s*억"), r"\1 x100M"), (re.compile(r"(\d[\d,.]*)\s*만"), r"\1 x10k"),
]


@functools.lru_cache(maxsize=1)
def _load() -> dict:
    return yaml.safe_load(PATH.read_text(encoding="utf-8")) or {}


def table() -> dict[str, str]:
    return _terms()


@functools.lru_cache(maxsize=1)
def _terms() -> dict[str, str]:
    return {str(k): str(v) for k, v in (_load().get("terms") or {}).items()}


@functools.lru_cache(maxsize=1)
def ui_terms() -> dict[str, str]:
    d = (yaml.safe_load(UI_PATH.read_text(encoding="utf-8")) or {}) if UI_PATH.exists() else {}
    return {str(k): str(v) for k, v in (d.get("terms") or {}).items()}


def exact(s: str) -> str | None:
    """사전에 그대로 있는 문장 (앞뒤 공백은 지키고 가운데만 본다)."""
    core = s.strip()
    hit = _terms().get(core) or ui_terms().get(core)
    return None if hit is None else s.replace(core, hit, 1)


@functools.lru_cache(maxsize=1)
def _patterns() -> list:
    return [(re.compile(rx), rep) for rx, rep in (_load().get("patterns") or [])]


@functools.lru_cache(maxsize=1)
def _keys() -> list[str]:
    return sorted(table(), key=len, reverse=True)


@functools.lru_cache(maxsize=1)
def _pattern():
    # 다른 한글 글자에 붙은 자리(학교 이름 속 '부천' 같은)는 바꾸지 않는다
    alt = "|".join(re.escape(k) for k in _keys())
    return re.compile(f"(?<![가-힣])(?:{alt})(?![가-힣])") if _keys() else None


def _api(s: str) -> str:
    try:
        import i18n
        return i18n.tr(s) if i18n.lang() != "ko" else s
    except Exception:
        return s


def _prefetch(run):
    """사전으로 못 옮긴 문자열을 모아 API에 한 번에 보내 캐시를 채운다 (문자열마다 요청하지 않도록)."""
    before = set(missing)
    missing.clear()
    run(False)
    todo = sorted(missing)
    missing.update(before)
    if not todo:
        return
    try:
        import i18n
        if i18n.lang() != "ko":
            i18n._api_batch(todo, i18n.lang())
    except Exception:
        pass


def _piece(s: str) -> str:
    """태그·자리표시 없는 조각 하나."""
    core = s.strip()
    if not core or not HANGUL.search(core):
        return s
    d = table()
    hit = exact(core)
    if hit is not None:
        return s.replace(core, hit)
    out = core
    for rx, rep in _patterns():
        out = rx.sub(rep, out)
    p = _pattern()
    if p:
        out = p.sub(lambda m: d[m.group(0)], out)
    for rx, rep in UNITS:
        out = rx.sub(rep, out)
    out = re.sub(r"\s{2,}", " ", out)
    return s.replace(core, out)


@functools.lru_cache(maxsize=8192)
def _local(s: str) -> str:
    hit = exact(s)
    if hit is not None:
        return hit
    return "".join(part if TAG.fullmatch(part) else _piece(part) for part in TAG.split(s))


missing: set[str] = set()   # 사전으로 다 못 옮긴 원문 (테스트·점검용)


def t(s, api: bool = True):
    """English 모드에서 부를 것. 한국어가 없으면 그대로. api=False면 사전만 쓰고 API 후보로도 모으지 않는다."""
    if not isinstance(s, str) or not HANGUL.search(s):
        return s
    out = _local(s)
    if HANGUL.search(out) and api is not None:
        missing.add(s)
        if api:
            got = _api(s)
            if got != s:
                return got
    return out


def _arr(v, api=True):
    """문자열 배열(또는 2차원 customdata)을 옮긴다."""
    if isinstance(v, str):
        return t(v, api)
    if isinstance(v, (list, tuple)):
        return type(v)(_arr(x, api) for x in v)
    try:
        import numpy as np
        if isinstance(v, np.ndarray) and v.dtype.kind in "OU":
            return np.vectorize(lambda x: _arr(x, api), otypes=[object])(v) if v.size else v
    except Exception:
        pass
    return v


MAX_API_ITEMS = 200


def _few(v) -> bool:
    try:
        import numpy as np
        return len(set(np.asarray(v, dtype=object).ravel().tolist())) <= MAX_API_ITEMS
    except Exception:
        return True


TRACE_ARR = ("x", "y", "labels", "text", "hovertext", "customdata")   # ids·parents는 내부 키라 두고 labels만 옮긴다


def _walk(node, api):
    """plotly 객체 dict(to_dict 결과)를 돌며 글자 칸을 바꾼다."""
    if isinstance(node, dict):
        for k, v in list(node.items()):
            if k in ("text", "title", "name", "hovertemplate", "texttemplate", "hovertext", "tickprefix",
                     "ticksuffix", "label") and isinstance(v, str):
                node[k] = t(v, api)
            elif k in TRACE_ARR + ("ticktext", "categoryarray") and not isinstance(v, (str, dict)):
                # 학교 이름 수천 개 같은 고유명사 배열은 API로 보내지 않는다 (사전·단위 규칙만)
                node[k] = _arr(v, api if _few(v) else None)
            elif k == "customdata":
                node[k] = _arr(v, api)
            elif isinstance(v, (dict, list)):
                _walk(v, api)
    elif isinstance(node, list):
        for x in node:
            if isinstance(x, (dict, list)):
                _walk(x, api)
    return node


def fig(f, api: bool = True):
    """plotly Figure 또는 dict를 영어로 옮긴 새 Figure."""
    try:
        import plotly.graph_objects as go
    except Exception:
        return f
    if not isinstance(f, (go.Figure, dict)):
        return f
    d = f.to_dict() if isinstance(f, go.Figure) else copy.deepcopy(f)
    if api:
        _prefetch(lambda a: _walk(copy.deepcopy(d), a))
    d = _walk(d, api)
    return go.Figure(d)


def cell(v):
    """표 칸: 사전에 있거나 사전·단위 규칙만으로 다 옮겨지는 값만 바꾼다 (학교 이름 같은 고유명사는 그대로)."""
    if not isinstance(v, str) or not HANGUL.search(v):
        return v
    out = _local(v)
    return v if HANGUL.search(out) else out


def frame(df, api: bool = True):
    import pandas as pd
    if not isinstance(df, pd.DataFrame):
        return df
    if api:
        _prefetch(lambda a: frame(df, a))
    out = df.copy()
    out.columns = pd.Index([t(c, api) if isinstance(c, str) else c for c in out.columns], name=t(out.columns.name, api))
    if any(isinstance(i, str) for i in out.index[:50]):
        out.index = pd.Index([t(i, api) if isinstance(i, str) else i for i in out.index], name=t(out.index.name, api))
    elif isinstance(out.index.name, str):
        out.index = out.index.rename(t(out.index.name, api))
    for c in out.columns:
        s = out[c]
        if s.dtype == object or str(s.dtype) in ("string", "str"):
            out[c] = s.map(cell)
    return out


def column_config(cc):
    """열 이름을 옮겼으니 column_config 키와 라벨도 같이 옮긴다."""
    if not isinstance(cc, dict):
        return cc
    out = {}
    for k, v in cc.items():
        if isinstance(v, dict):
            v = dict(v)
            if isinstance(v.get("label"), str):
                v["label"] = t(v["label"])
            if isinstance(v.get("type_config"), dict):
                tc = dict(v["type_config"])
                if isinstance(tc.get("display_text"), str):
                    tc["display_text"] = t(tc["display_text"])
                v["type_config"] = tc
        out[t(k) if isinstance(k, str) else k] = v
    return out
