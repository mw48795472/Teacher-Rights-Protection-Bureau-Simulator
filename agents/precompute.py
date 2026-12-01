"""발표용: 모든 시나리오의 에이전트 시뮬레이션 결과를 미리 돌려 data/agent_runs/에 저장한다.

세 구조(기존 분산·교권보호단, 참고용 드라마식)를 최대 행동 15회로 config/scenarios.yaml의 시나리오를 하나씩 돌리고,
English 대본까지 만들어 함께 저장한다. 시나리오 하나가 끝날 때마다 파일을 쓰므로 중간에 끊겨도
다시 실행하면 이미 저장된 시나리오는 건너뛴다 (--force로 다시 만들기).

    python -m agents.precompute                 # 전부 (이미 있는 것은 건너뜀)
    python -m agents.precompute --only 1 4      # 1번·4번 시나리오만 (번호는 1부터)
    python -m agents.precompute --force         # 이미 있어도 다시
    python -m agents.precompute --no-english    # English 대본은 만들지 않음

ANTHROPIC_API_KEY가 필요하다 (.env 또는 환경 변수). 키 없이 돌리면 오프라인 예시 결과밖에 안 나와서
--offline을 주지 않으면 멈춘다. 키는 결과 파일에 들어가지 않는다.
"""
from __future__ import annotations

import argparse
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent

STRUCTURE_KEYS = ["distributed", "integrated", "drama"]   # 화면 기본(분산·교권보호단) + 참고용 드라마식


def _run_scenario(spec: dict, retriever, turns: int, english: bool, retries: int) -> tuple[dict, dict, dict]:
    from . import drama_en
    from .drama import build_script
    from .llm import llm_enabled, minor_model_name, model_name, reset_stats, stats_summary
    from .runner import run_agents

    reset_stats()
    t0 = time.perf_counter()
    runs = {}
    for attempt in range(retries + 1):
        with ThreadPoolExecutor(len(STRUCTURE_KEYS)) as ex:
            futs = {k: ex.submit(run_agents, spec, k, retriever, turns) for k in STRUCTURE_KEYS if k not in runs}
            for k, f in futs.items():
                runs[k] = f.result()
        # Claude 호출이 중간에 실패하면 그 차례만 오프라인 예시로 내려가 'mixed'가 된다. 그런 구조만 다시 돌린다
        bad = [k for k, r in runs.items() if llm_enabled() and r.mode != "llm"]
        if not bad or attempt == retries:
            break
        print(f"   ↻ {', '.join(bad)}: Claude 호출이 일부 실패해 다시 돌립니다", flush=True)
        for k in bad:
            runs.pop(k)
    elapsed = time.perf_counter() - t0

    en = {}
    if english:
        en = drama_en.english_many({k: build_script(r, spec["name"]) for k, r in runs.items()})
    meta = {
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "model": model_name() if llm_enabled() else "offline",
        "minor_model": minor_model_name() if llm_enabled() else "offline",
        "modes": {k: r.mode for k, r in runs.items()},
        "seconds": round(elapsed, 1),
        "calls": stats_summary().get("호출 수", 0),
    }
    return runs, en, meta


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="시나리오별 에이전트 시뮬레이션 결과를 미리 저장")
    ap.add_argument("--only", type=int, nargs="*", help="돌릴 시나리오 번호 (1부터). 없으면 전부")
    ap.add_argument("--turns", type=int, default=None, help="최대 행동 수 (기본: 화면 기본값 20)")
    ap.add_argument("--force", action="store_true", help="이미 저장된 시나리오도 다시 돌린다")
    ap.add_argument("--no-english", action="store_true", help="English 대본을 만들지 않는다")
    ap.add_argument("--offline", action="store_true", help="키 없이 오프라인 예시로 저장 (구조 확인용, 발표용 아님)")
    ap.add_argument("--retries", type=int, default=2, help="Claude 호출이 일부 실패한 구조를 다시 돌릴 횟수")
    ap.add_argument("--out", type=Path, default=None, help="저장 폴더 (기본 data/agent_runs)")
    args = ap.parse_args(argv)

    load_dotenv(ROOT / ".env")
    from .llm import llm_enabled
    if not llm_enabled() and not args.offline:
        print("ANTHROPIC_API_KEY가 없습니다. .env에 키를 넣거나 환경 변수로 넘겨 주세요 "
              "(구조만 확인하려면 --offline).", file=sys.stderr)
        return 2

    from collector.pipeline import load_corpus
    from rag.retriever import Retriever

    from . import saved
    from .runner import DEFAULT_TURNS
    turns = args.turns or DEFAULT_TURNS
    specs = yaml.safe_load((ROOT / "config" / "scenarios.yaml").read_text(encoding="utf-8"))["scenarios"]
    picks = [i - 1 for i in args.only] if args.only else list(range(len(specs)))
    retriever = Retriever(load_corpus())
    out = args.out or saved.DIR

    t_all = time.perf_counter()
    done, failed = 0, []
    for i in picks:
        spec = specs[i]
        p = saved.path_for(spec, out)
        old = None if args.force else saved.load(spec, base=out)
        if old and set(STRUCTURE_KEYS) <= set(old.runs):
            print(f"[{i + 1:>2}/{len(specs)}] {spec['name']} … 이미 있음, 건너뜀 ({p.name})", flush=True)
            continue
        # 예전 파일(교권보호단·드라마식만)은 기존 분산 구조가 빠져 있어 다시 만든다
        print(f"[{i + 1:>2}/{len(specs)}] {spec['name']} … 실행 중", flush=True)
        try:
            runs, en, meta = _run_scenario(spec, retriever, turns, not args.no_english, args.retries)
        except Exception as e:  # 한 시나리오가 실패해도 나머지는 계속
            print(f"   ✗ 실패: {type(e).__name__}: {e}", flush=True)
            failed.append(i + 1)
            continue
        saved.save(spec, runs, turns, en, meta, base=out)
        done += 1
        summary = " · ".join(f"{k} 행동 {r.metrics['행동 수']}회 차단 {r.metrics['차단']}회 ({r.mode})"
                             for k, r in runs.items())
        print(f"   ✓ {meta['seconds']}초, Claude 호출 {meta['calls']}회 · {summary}"
              f"{' · English 대본 저장' if en else ''} → {p.relative_to(ROOT) if p.is_relative_to(ROOT) else p}",
              flush=True)
    print(f"\n끝: {done}개 저장, {len(failed)}개 실패{(' (' + ', '.join(map(str, failed)) + '번)') if failed else ''}"
          f", 전체 {time.perf_counter() - t_all:.0f}초", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
