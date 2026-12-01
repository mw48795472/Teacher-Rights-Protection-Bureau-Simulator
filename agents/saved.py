"""미리 저장해 둔 에이전트 시뮬레이션 결과 (발표용).

Claude 모드로 한 번 돌리면 1분 넘게 걸리므로, config/scenarios.yaml의 시나리오마다 세 구조(기존 분산·교권보호단·참고용 드라마식)를
미리 돌려 data/agent_runs/에 JSON으로 남겨 둔다. 화면에서 시나리오를 고르면 이 결과를 바로 보여 주고,
'새로 실행'을 누를 때만 Claude를 다시 부른다.

- 파일 하나 = 시나리오 하나. 파일 이름은 시나리오 이름의 해시라 순서를 바꿔도 맞는 파일을 찾는다.
- 시나리오 설명·유형·심각도가 바뀌면(사안 문장이 달라지면) 낡은 결과로 보고 쓰지 않는다.
- English 대본(drama_en)도 함께 저장해 두면 English 모드에서도 번역을 기다리지 않는다.

만들기: python -m agents.precompute  (자세한 옵션은 agents/precompute.py)
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
import os
from pathlib import Path

from .drama import Scene, Script, build_script
from .runner import AgentRun, case_text

DIR = Path(__file__).resolve().parent.parent / "data" / "agent_runs"
VERSION = 1


def slug(name: str) -> str:
    return hashlib.sha1(name.encode("utf-8")).hexdigest()[:12]


def path_for(spec: dict, base: Path | None = None) -> Path:
    return (base or DIR) / f"{slug(spec['name'])}.json"


# ── 대본(Script) 직렬화 (English 대본 저장용) ──
def script_to_dict(sc: Script) -> dict:
    d = dataclasses.asdict(sc)
    d["cast"] = [list(c) for c in sc.cast]
    d["acts"] = [[act, [dataclasses.asdict(x) for x in xs]] for act, xs in sc.acts]
    return d


def script_from_dict(d: dict) -> Script:
    d = dict(d)
    d["cast"] = [tuple(c) for c in d.get("cast", [])]
    d["acts"] = [(act, [Scene(**x) for x in xs]) for act, xs in d.get("acts", [])]
    return Script(**d)


# ── 저장·불러오기 ──
def save(spec: dict, runs: dict[str, AgentRun], max_turns: int, scripts_en: dict[str, Script] | None = None,
         meta: dict | None = None, base: Path | None = None) -> Path:
    p = path_for(spec, base)
    p.parent.mkdir(parents=True, exist_ok=True)
    body = {
        "version": VERSION,
        "scenario": spec["name"],
        "case": case_text(spec),
        "max_turns": max_turns,
        **(meta or {}),
        "runs": {k: r.to_dict() for k, r in runs.items()},
        "scripts_en": {k: script_to_dict(s) for k, s in (scripts_en or {}).items()},
    }
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(body, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, p)   # 중간에 끊겨도 반쯤 쓴 파일이 남지 않게
    return p


@dataclasses.dataclass
class Saved:
    scenario: str
    runs: dict[str, AgentRun]
    scripts_en: dict[str, Script]
    max_turns: int
    meta: dict


def load(spec: dict, retriever=None, base: Path | None = None) -> Saved | None:
    """시나리오의 저장 결과. 없거나, 읽을 수 없거나, 사안 문장이 바뀌었으면 None."""
    p = path_for(spec, base)
    if not p.exists():
        return None
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        if d.get("version") != VERSION or d.get("case") != case_text(spec):
            return None
        runs = {k: AgentRun.from_dict(r, retriever) for k, r in d["runs"].items()}
        en = {k: script_from_dict(s) for k, s in (d.get("scripts_en") or {}).items()}
    except (OSError, ValueError, KeyError, TypeError):
        return None
    meta = {k: v for k, v in d.items() if k not in ("runs", "scripts_en", "version", "scenario", "case", "max_turns")}
    seed_english(spec["name"], runs, en)
    return Saved(d["scenario"], runs, en, int(d.get("max_turns", 0)), meta)


def seed_english(scenario_name: str, runs: dict[str, AgentRun], scripts_en: dict[str, Script]) -> None:
    """저장된 English 대본을 drama_en 캐시에 넣어, 화면이 english_many()를 불러도 Claude를 다시 부르지 않게 한다."""
    from . import drama_en
    for k, en in scripts_en.items():
        if k in runs:
            ko = build_script(runs[k], scenario_name)
            with drama_en._lock:
                drama_en._cache[drama_en._key(ko)] = en
