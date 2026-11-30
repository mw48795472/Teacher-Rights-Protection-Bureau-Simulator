"""영어 번역 캐시를 미리 채운다 (배포 전 한 번 돌려 두면 English로 바꿀 때 API를 기다리지 않는다).

    python -m app.i18n_warm            # 모든 페이지를 English로 한 번씩 그려 사전에 없는 문장을 API로 번역 → .cache/i18n_en.json
    python -m app.i18n_warm --promote  # .cache/i18n_en.json 에 쌓인 번역을 config/ui_en.yaml 사전으로 옮김 (커밋용)
    python -m app.i18n_warm --missing  # API 없이, 사전에 없는 문장만 목록으로 (사전 보강용)

GOOGLE_TRANSLATE_API_KEY 가 있어야 첫 번째가 번역을 채운다. 숫자가 결과마다 바뀌는 문장은 사전으로 옮겨도 다시 쓰이지 않는다.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "app"
for p in (str(APP), str(ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

import yaml  # noqa: E402

import i18n  # noqa: E402

PAGES = [APP / "Home.py", *sorted((APP / "pages").glob("*.py"))]


def _render(collect: bool) -> set[str]:
    """English로 모든 페이지를 그린다. collect면 API 대신 보낼 문장만 모은다."""
    from streamlit.testing.v1 import AppTest
    seen: set[str] = set()
    real = i18n.translate_many
    if collect:
        def fake(texts, target="en", key=None, client=None):
            seen.update(texts)
            return texts
        i18n.translate_many = fake
        i18n.api_key = lambda: "collect-only"
    try:
        for page in PAGES:
            for query in ({}, {"view": "trace"}) if page.name.startswith("1_") else ({},):
                at = AppTest.from_file(str(page), default_timeout=600)
                at.session_state["ui_lang"] = "en"
                at.session_state["ui_lang_label"] = "English"
                at.query_params.update(query)
                at.run()
                print(f"{page.name} {query or ''}: ok", file=sys.stderr)
    finally:
        i18n.translate_many = real
    return seen


def promote():
    cache = ROOT / ".cache" / "i18n_en.json"
    ui = ROOT / "config" / "ui_en.yaml"
    got = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {}
    text = ui.read_text(encoding="utf-8")
    head = "".join(line for line in text.splitlines(keepends=True) if line.startswith("#"))
    terms = (yaml.safe_load(text) or {}).get("terms") or {}
    added = {k: v for k, v in got.items() if k not in terms}
    terms.update(added)
    ui.write_text(head + yaml.safe_dump({"terms": terms}, allow_unicode=True, sort_keys=False, width=1000),
                  encoding="utf-8")
    print(f"{len(added)}개를 config/ui_en.yaml로 옮겼습니다.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--promote", action="store_true")
    ap.add_argument("--missing", action="store_true")
    a = ap.parse_args()
    if a.promote:
        return promote()
    if a.missing:
        for s in sorted(_render(collect=True)):
            print(json.dumps(s, ensure_ascii=False))
        return
    if not i18n.api_key():
        sys.exit("GOOGLE_TRANSLATE_API_KEY가 없습니다. --missing 으로 사전에 없는 문장만 볼 수 있습니다.")
    _render(collect=False)
    print(f"캐시: {ROOT / '.cache' / 'i18n_en.json'}")


if __name__ == "__main__":
    main()
