"""대본(Script)을 English 모드용으로 옮긴다.

한 줄씩 기계 번역하면 장면 사이 흐름이 끊기고, 인물 이름이 장면마다 달라지고, 웹툰 말풍선에 안 맞게 길어진다.
그래서 두 갈래로 나눈다.

- 매번 같은 글자(인물 이름, 장소, 막 이름, 판정 자막, 에필로그, 등장인물 소개)는 config/drama_en.yaml 사전으로
  바로 만든다. 인물 이름은 같은 화면의 인물관계도(relmap.EN)와 똑같이 쓴다.
- 실행마다 달라지는 글자(지문, 대사, 조건부 허용의 조건, 시나리오 이름)는 Claude를 **한 번** 불러 대본 전체를
  보고 자연스러운 영어로 옮기게 한다 (말풍선 길이, 인물 말투, 앞뒤 장면 흐름을 함께 본다).
  빠르게 끝나도록 조연 모델(기본 Haiku)을 쓰고, ANTHROPIC_TRANSLATE_MODEL로 바꿀 수 있다.
- Claude를 못 쓰면 넘겨받은 번역 함수(Google 번역)로 남은 문장만 한 번에 옮기고, 그것도 없으면 사전에 있는 것만 옮긴다.

같은 대본은 다시 옮기지 않도록 프로세스 안에 결과를 남긴다.
"""
from __future__ import annotations

import copy
import functools
import hashlib
import json
import os
import re
import threading
from pathlib import Path
from typing import Callable

import yaml
from pydantic import BaseModel, Field

from .drama import Scene, Script
from .llm import LLMUnavailable, call_structured, llm_enabled, minor_model_name

PATH = Path(__file__).resolve().parent.parent / "config" / "drama_en.yaml"
HANGUL = re.compile(r"[가-힣]")
BLOCKED_KO = " 그러나 실행되지 못한다."
BLOCKED_EN = " But it never gets that far."

Translator = Callable[[list[str]], list[str]]


@functools.lru_cache(maxsize=1)
def _d() -> dict:
    return yaml.safe_load(PATH.read_text(encoding="utf-8")) or {}


def _get(section: str, key: str) -> str:
    return str((_d().get(section) or {}).get(key, key))


def role(actor: str) -> str:
    """인물관계도와 같은 영어 이름 (예: 상근 전담관 → Lead officer)."""
    from .relmap import EN, NODE
    short = NODE.get(actor, (None, None, actor))[2]
    return EN.get(short, EN.get(actor, actor))


def place(p: str) -> str:
    return _get("places", p)


def phrase(s: str) -> str | None:
    hit = (_d().get("phrases") or {}).get(s.strip())
    return None if hit is None else str(hit)


@functools.lru_cache(maxsize=1)
def _ui_terms() -> dict:
    """화면 사전(config/ui_en.yaml). 시나리오 이름을 선택 상자와 똑같이 옮기는 데 쓴다."""
    try:
        d = yaml.safe_load(PATH.with_name("ui_en.yaml").read_text(encoding="utf-8")) or {}
    except OSError:
        return {}
    return {str(k): str(v) for k, v in (d.get("terms") or {}).items()}


def model() -> str:
    return os.environ.get("ANTHROPIC_TRANSLATE_MODEL") or minor_model_name()


# ── 사전으로 만드는 글자 ──────────────────────────────────────
def caption(x: Scene, condition_en: str = "") -> str:
    if x.decision == "차단":
        alt = ""
        if x.alt_intent:
            who = role(x.alt_actor or x.actor)
            alt = f" → {who} should {_get('intents', x.alt_intent)} instead"
        return f"Compliance: Blocked ({_get('categories', x.category)}){alt}"
    if x.category == "교육활동 침해 해당":
        return "Compliance: Violation of teaching rights (protection needed)"
    if x.decision == "조건부 허용":
        return f"Compliance: Allowed with conditions ({condition_en or _get('categories', x.category)})"
    return ""


def ending(f: dict) -> str:
    if not f:
        return ""
    n, b, u, t = f["actions"], f["blocked"], f["unhandled"], f["teacher"]
    out = "The case is closed. " if f["closed"] else "The case is still open. "
    out += (f"Law or ordinance blocked {b} of {n} actions" if b else f"None of the {n} actions were blocked by law")
    out += (f", and {u} follow-up step{'s' if u != 1 else ''} slipped through because no one owned "
            f"{'them' if u != 1 else 'it'}." if u else ", and every follow-up step had someone in charge.")
    out += (f" The teacher had to step in personally in {t} scene{'s' if t != 1 else ''}." if t
            else " The teacher never had to step in personally.")
    return out


def _title(sc: Script, scenario_en: str) -> str:
    s = (_d().get("structures") or {}).get(sc.structure) or {}
    return f"{scenario_en} — {s.get('name', sc.structure)}"


# ── Claude 한 번 호출 ────────────────────────────────────────
class SceneEN(BaseModel):
    no: int
    direction: str = Field(description="The stage direction in English: present tense, one short sentence")
    line: str = Field(description="The spoken line in English, natural and in character, short enough for a speech bubble")


class ScriptEN(BaseModel):
    scenario: str = Field(default="", description="The scenario name in English (keep place names and years); "
                                                  "empty if the input already gives it in English")
    scenes: list[SceneEN]
    conditions: list[str] = Field(description="Each condition in English, same order as given")


SYSTEM = """You localize a Korean webtoon script into English for English-speaking readers.
You get the whole script at once: every scene's place, speaker, stage direction and spoken line, plus the compliance ruling shown as a caption.
Rules:
- Read the whole script first and translate it as one story, so names, tone and references stay consistent from scene to scene.
- Write the way an English-language webtoon or TV drama would: contractions, plain idiomatic speech, each character's own voice (an angry parent, an exhausted teacher, a calm officer, a brash agent). Never translate word for word.
- Keep each spoken line short enough for a speech bubble: one or two short sentences, about 20 words at most. Keep a line's meaning; you may trim filler.
- Stage directions: present tense, third person, one short sentence, starting with a verb or the character (e.g. "Files a complaint with the school...").
- Refer to people only by the English names in the glossary (e.g. "the lead officer", "the committee"). Korean honorifics like 선생님 become "you", the person's role, or are dropped; 어머님 becomes "ma'am" or is dropped. Do not invent personal names.
- Keep legal and form references accurate and short (e.g. "Form 5", "the committee", "a criminal complaint"). Do not add events, people or numbers.
- If a line starts with "(무전)", start the English line with "(radio)".
- Output no Korean at all."""


def _payload(sc: Script) -> dict:
    scenes = [x for _, xs in sc.acts for x in xs]
    return {
        "scenario": _ui_terms().get(sc.scenario, sc.scenario),
        "structure": ((_d().get("structures") or {}).get(sc.structure) or {}).get("name", ""),
        "glossary": {**{a: role(a) for a in {x.actor for x in scenes}},
                     **{x.place: place(x.place) for x in scenes}},
        "scenes": [{"no": x.no, "place": place(x.place), "speaker": role(x.actor),
                    "direction": x.direction.removesuffix(BLOCKED_KO),
                    "blocked": x.decision == "차단", "line": x.line, "ruling": caption(x)} for x in scenes],
        "conditions": [x.condition for x in scenes if x.decision == "조건부 허용" and x.condition],
    }


def _claude(p: dict) -> ScriptEN | None:
    if not llm_enabled():
        return None
    user = ("Translate this script into natural English. Return every scene by its number.\n\n"
            + json.dumps(p, ensure_ascii=False, indent=1))
    try:
        out = call_structured(SYSTEM, user, ScriptEN, effort="low", max_tokens=8000, model=model())
    except LLMUnavailable:
        return None
    return out


# ── 맞춰 끼우기 ──────────────────────────────────────────────
_cache: dict[str, Script] = {}
_lock = threading.Lock()


def _key(sc: Script) -> str:
    from .drama import script_text
    return hashlib.sha1(script_text(sc).encode()).hexdigest()


def english(sc: Script, translate: Translator | None = None) -> Script:
    """영어 대본 (actor·place 키는 한국어로 두고, 보이는 글자만 영어). 실패해도 예외 없이 가능한 만큼 옮긴다."""
    if sc.lang == "en":
        return sc
    k = _key(sc)
    with _lock:
        if k in _cache:
            return _cache[k]
    p = _payload(sc)
    got = _claude(p)
    lines: dict[int, tuple[str, str]] = {}
    conds: dict[str, str] = {}
    scenario = ""
    if got:
        # 한국어가 남은 칸은 버리고 아래 대체 경로로 옮긴다
        lines = {s.no: (s.direction.strip(), s.line.strip().strip('"“”')) for s in got.scenes
                 if not HANGUL.search(s.direction + s.line)}
        conds = {k: v for k, v in zip(p["conditions"], got.conditions) if not HANGUL.search(v)}
        scenario = "" if HANGUL.search(got.scenario) else got.scenario.strip()
    if sc.scenario in _ui_terms():
        scenario = _ui_terms()[sc.scenario]
    # Claude가 빠뜨린 것(또는 Claude를 못 쓴 경우): 사전 → 번역 함수 → 원문
    todo: list[str] = []
    for s in p["scenes"]:
        if s["no"] not in lines:
            todo += [s["direction"], s["line"]]
    todo += [c for c in p["conditions"] if c not in conds]
    if not scenario:
        todo.append(sc.scenario)
    todo = [t for t in dict.fromkeys(todo) if t and phrase(t) is None and HANGUL.search(t)]
    machine = dict(zip(todo, translate(todo))) if (translate and todo) else {}

    def fill(t: str) -> str:
        return phrase(t) or machine.get(t) or t

    scenario = scenario or fill(sc.scenario)
    out = copy.deepcopy(sc)
    out.lang = "en"
    out.title = _title(sc, scenario)
    out.logline = str(((_d().get("structures") or {}).get(sc.structure) or {}).get("logline", sc.logline)).strip()
    out.cast = [(n, _get("personas", n)) for n, _ in sc.cast]
    out.ending = ending(sc.facts) or fill(sc.ending)
    out.acts = []
    for act, scenes in sc.acts:
        xs = []
        for x in scenes:
            y = copy.copy(x)
            d, line = lines.get(x.no) or (fill(x.direction.removesuffix(BLOCKED_KO)), fill(x.line))
            if x.decision == "차단" and d and not d.endswith(BLOCKED_EN.strip()):
                d = d.rstrip() + BLOCKED_EN
            y.direction, y.line = d, line
            y.caption = caption(x, conds.get(x.condition) or (fill(x.condition) if x.condition else ""))
            y.unhandled = [_get("triggers", u) for u in x.unhandled]
            xs.append(y)
        out.acts.append((_get("acts", act), xs))
    with _lock:
        _cache[k] = out
    return out


def english_many(scripts: dict[str, Script], translate: Translator | None = None) -> dict[str, Script]:
    """여러 구조의 대본을 동시에 옮긴다 (구조 수만큼 기다리지 않게)."""
    from concurrent.futures import ThreadPoolExecutor
    if not scripts:
        return {}
    with ThreadPoolExecutor(len(scripts)) as ex:
        futs = {k: ex.submit(english, s, translate) for k, s in scripts.items()}
        return {k: f.result() for k, f in futs.items()}
