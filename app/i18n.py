"""다국어(한국어/English) 모드.

사이드바에서 English를 고르면 화면에 나가는 한국어 문자열을 Google Cloud Translation API(v2)로
번역해 보여 준다. 각 페이지 코드는 그대로 두고, Streamlit의 텍스트 출력 함수를 감싸서 처리한다.

- 키: GOOGLE_TRANSLATE_API_KEY (.env 또는 Streamlit Secrets)
- 먼저 하드코딩 사전(config/ui_en.yaml 화면 문장, config/viz_en.yaml 차트 라벨)에서 찾는다. 여기 있으면 API를 부르지 않아
  언어를 바꿔도 바로 나온다.
- 사전에 없는 문장만 API로 보내고, 결과는 메모리와 .cache/i18n_<언어>.json에 남겨 다음 실행부터 바로 쓴다.
- HTML은 태그 사이 글자 조각만 찾고 보낸다 (SVG 좌표·스타일은 보내지 않음).
- 키가 없거나 번역이 실패하면 사전에 있는 것만 영어, 나머지는 원문(한국어)으로 보여 준다.
- 표·차트 안의 글자(열 이름, 축 제목, 범례, 주석)는 viz_i18n.py가 옮긴다.
"""
from __future__ import annotations

import functools
import json
import os
import re
from pathlib import Path

import httpx
import streamlit as st
from streamlit.delta_generator import DeltaGenerator

URL = "https://translation.googleapis.com/language/translate/v2"
HANGUL = re.compile(r"[가-힣]")
LANGS = {"한국어": "ko", "English": "en"}
_cache: dict[tuple[str, str], str] = {}
_failed = {"reason": ""}
_loaded: set[str] = set()

# 첫 번째 인자(본문 또는 라벨)를 번역할 함수들
TEXT_FUNCS = ["title", "header", "subheader", "markdown", "caption", "text", "info", "success", "warning",
              "error", "expander", "button", "link_button", "download_button", "selectbox", "multiselect",
              "slider", "radio", "toggle", "checkbox", "number_input", "text_input", "file_uploader",
              "metric", "status", "spinner", "segmented_control", "pills", "select_slider"]


def api_key() -> str | None:
    return os.environ.get("GOOGLE_TRANSLATE_API_KEY") or None


def lang() -> str:
    try:
        return st.session_state.get("ui_lang", "ko")
    except Exception:
        return "ko"


def translate_many(texts: list[str], target: str = "en", key: str | None = None,
                   client: httpx.Client | None = None) -> list[str]:
    """한 번의 요청으로 여러 문장을 번역. HTML이 섞인 문장은 html 형식으로 보내 태그를 보존한다."""
    key = key or api_key()
    if not key or not texts:
        return texts
    out = list(texts)
    todo = [i for i, t in enumerate(texts) if (t, target) not in _cache]
    groups = {"html": [i for i in todo if "<" in texts[i]], "text": [i for i in todo if "<" not in texts[i]]}
    own = client is None
    client = client or httpx.Client(timeout=15)
    try:
        for fmt, idx in groups.items():
            for s in range(0, len(idx), 100):   # API 한 번에 최대 128개
                chunk = idx[s:s + 100]
                try:
                    r = client.post(URL, params={"key": key}, json={
                        "q": [texts[i] for i in chunk], "source": "ko", "target": target, "format": fmt})
                    r.raise_for_status()
                    got = [t["translatedText"] for t in r.json()["data"]["translations"]]
                except (httpx.HTTPError, KeyError, ValueError) as e:
                    _failed["reason"] = type(e).__name__  # 키가 든 URL은 남기지 않는다
                    return [_cache.get((t, target), t) for t in texts]
                for i, tr in zip(chunk, got):
                    if fmt == "text":
                        import html
                        tr = html.unescape(tr)
                    _cache[(texts[i], target)] = tr
    finally:
        if own:
            client.close()
    return [_cache.get((t, target), t) for t in out]


_SEG = re.compile(r"(<[^>]+>)")


def _cache_path(target: str) -> Path:
    return Path(__file__).resolve().parent.parent / ".cache" / f"i18n_{target}.json"


def _load_disk(target: str):
    """API로 번역해 둔 문장을 디스크에서 읽어 메모리 캐시에 올린다 (프로세스를 다시 띄워도 남도록)."""
    if target in _loaded:
        return
    _loaded.add(target)
    try:
        for k, v in json.loads(_cache_path(target).read_text(encoding="utf-8")).items():
            _cache.setdefault((k, target), v)
    except (OSError, ValueError):
        pass


def _save_disk(target: str):
    try:
        path = _cache_path(target)
        path.parent.mkdir(parents=True, exist_ok=True)
        data = {k: v for (k, t), v in _cache.items() if t == target}
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
        tmp.replace(path)
    except OSError:
        pass


def _known(text: str, target: str) -> str | None:
    """하드코딩 사전 → 캐시(메모리·디스크) 순서로 찾는다. 없으면 None."""
    import viz_i18n as V
    if target == "en":
        hit = V.exact(text)
        if hit is not None:
            return hit
    _load_disk(target)
    return _cache.get((text, target))


def _api_batch(texts: list[str], target: str):
    """사전·캐시에 없는 문장만 한 번에 API로 보내고 디스크 캐시에 남긴다."""
    todo = sorted({t for t in texts if _known(t, target) is None})
    if not todo or not api_key():
        return
    before = len(_cache)
    translate_many(todo, target)
    if len(_cache) > before:
        _save_disk(target)


def _offline(text: str, target: str) -> str:
    """API 없이: 차트 라벨 사전(부분 치환·단위 규칙)으로 한국어가 다 사라질 때만 쓴다."""
    if target != "en":
        return text
    import viz_i18n as V
    out = V._local(text)
    return text if HANGUL.search(out) else out


def tr(text):
    """English 모드일 때 한국어가 든 문자열만 번역.

    하드코딩 사전과 캐시에서 먼저 찾고, 없는 것만 API로 보낸다. HTML은 태그 사이 글자 조각별로 나눠
    찾으므로(태그·속성·SVG 좌표는 보내지 않음) 긴 HTML도 바뀐 조각만 한 번의 요청으로 번역된다.
    """
    target = lang()
    if target == "ko" or not isinstance(text, str) or not HANGUL.search(text):
        return text
    hit = _known(text, target)
    if hit is not None:
        return hit
    if "<" not in text:
        off = _offline(text, target)
        if off != text:     # 라벨 사전만으로 다 옮겨짐 (API 불필요)
            return off
        _api_batch([text], target)
        return _known(text, target) or text
    parts = _SEG.split(text)
    cores = [p.strip() for p in parts if not _SEG.fullmatch(p) and HANGUL.search(p)]
    cores = [c for c in cores if _offline(c, target) == c]
    _api_batch(cores, target)
    out = []
    for p in parts:
        core = p.strip()
        if _SEG.fullmatch(p) or not HANGUL.search(p):
            out.append(p)
        else:
            got = _known(core, target)
            out.append(p.replace(core, got if got is not None else _offline(core, target), 1))
    return "".join(out)


def _wrap(fn):
    @functools.wraps(fn)
    def inner(*args, **kwargs):
        if lang() != "ko":
            # 메서드(self, body, ...) / 모듈 함수(body, ...) 모두 첫 문자열 인자를 번역
            args = list(args)
            pos = 1 if args and isinstance(args[0], DeltaGenerator) else 0
            if len(args) > pos and isinstance(args[pos], str):
                args[pos] = tr(args[pos])
            for k in ("label", "body", "help"):
                if isinstance(kwargs.get(k), str):
                    kwargs[k] = tr(kwargs[k])
            if "format_func" in kwargs and callable(kwargs["format_func"]):
                f = kwargs["format_func"]
                kwargs["format_func"] = lambda x, f=f: tr(f(x))
        return fn(*args, **kwargs)
    inner._i18n = True
    return inner


def _tabs(fn):
    @functools.wraps(fn)
    def inner(*args, **kwargs):
        if lang() != "ko":
            args = list(args)
            pos = 1 if args and isinstance(args[0], DeltaGenerator) else 0
            if len(args) > pos:
                args[pos] = [tr(t) for t in args[pos]]
        return fn(*args, **kwargs)
    inner._i18n = True
    return inner


def _label_only(fn):
    """page_link: 첫 인자는 페이지 경로라 두고 label만 옮긴다."""
    @functools.wraps(fn)
    def inner(*args, **kwargs):
        if lang() != "ko" and isinstance(kwargs.get("label"), str):
            kwargs["label"] = tr(kwargs["label"])
        return fn(*args, **kwargs)
    inner._i18n = True
    return inner


def _chart(fn, kind: str):
    """plotly_chart / dataframe / table: 첫 인자(그림·표)와 열 설정을 영어로."""
    @functools.wraps(fn)
    def inner(*args, **kwargs):
        if lang() != "ko":
            import viz_i18n as V
            args = list(args)
            pos = 1 if args and isinstance(args[0], DeltaGenerator) else 0
            conv = V.fig if kind == "fig" else V.frame
            if len(args) > pos:
                args[pos] = conv(args[pos])
            for k in ("figure_or_data", "data"):
                if k in kwargs:
                    kwargs[k] = conv(kwargs[k])
            if kind == "frame":
                if "column_config" in kwargs:
                    kwargs["column_config"] = V.column_config(kwargs["column_config"])
                if isinstance(kwargs.get("column_order"), (list, tuple)):
                    kwargs["column_order"] = [V.t(c) for c in kwargs["column_order"]]
        return fn(*args, **kwargs)
    inner._i18n = True
    return inner


def selector():
    """사이드바 언어 선택. 라벨은 번역하지 않도록 원본 함수로 그린다."""
    radio = getattr(DeltaGenerator.radio, "__wrapped__", DeltaGenerator.radio)
    choice = radio(st.sidebar, "언어 / Language", list(LANGS), horizontal=True, key="ui_lang_label",
                   index=list(LANGS.values()).index(lang()))
    st.session_state["ui_lang"] = LANGS[choice]
    if LANGS[choice] != "ko" and not api_key():
        cap = getattr(DeltaGenerator.caption, "__wrapped__", DeltaGenerator.caption)
        cap(st.sidebar, "Showing pre-translated labels only; other text stays in Korean "
                        "(add GOOGLE_TRANSLATE_API_KEY for full translation).")
    elif _failed["reason"]:
        cap = getattr(DeltaGenerator.caption, "__wrapped__", DeltaGenerator.caption)
        cap(st.sidebar, f"Translation failed ({_failed['reason']}); showing Korean.")


def install():
    if getattr(DeltaGenerator.markdown, "_i18n", False):
        return
    for name in TEXT_FUNCS:
        if hasattr(DeltaGenerator, name):
            setattr(DeltaGenerator, name, _wrap(getattr(DeltaGenerator, name)))
        if hasattr(st, name):
            setattr(st, name, _wrap(getattr(st, name)) if name != "spinner" else _wrap(getattr(st, name)))
    DeltaGenerator.tabs = _tabs(DeltaGenerator.tabs)
    DeltaGenerator.page_link = _label_only(DeltaGenerator.page_link)
    st.page_link = _label_only(st.page_link)
    for name, kind in (("plotly_chart", "fig"), ("dataframe", "frame"), ("table", "frame")):
        setattr(DeltaGenerator, name, _chart(getattr(DeltaGenerator, name), kind))
        setattr(st, name, _chart(getattr(st, name), kind))
    st.tabs = _tabs(st.tabs)
    # 페이지마다 set_page_config 직후 언어 선택을 그린다
    orig = st.set_page_config

    @functools.wraps(orig)
    def page_config(*a, **k):
        r = orig(*a, **k)
        selector()
        return r
    st.set_page_config = page_config
