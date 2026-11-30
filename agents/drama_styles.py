"""대본(Script)을 화면에 그리는 다섯 가지 스타일 시안.

- screenplay : 시나리오 원고   (나눔명조 · 흰 원고지, 장면 번호 여백, 인물 이름 가운데)
- chat       : 메신저 대화     (Noto Sans KR · 말풍선, 피해 교원은 오른쪽, 판정은 가운데 알림)
- webtoon    : 웹툰 컷         (도현·주아 · 장면마다 컷 테두리, 말풍선, 판정은 도장)
- novel      : 소설 문단       (고운바탕 · 지문은 서술, 대사는 따옴표, 막마다 첫 글자 장식)
- stage      : 무대·방송 자막  (나눔고딕·송명 · 어두운 무대 카드, 판정은 하단 자막 띠)

html(script, style) 은 st.html 에 바로 넣을 수 있는 HTML 조각(<style> 포함)을 돌려준다.
글꼴은 Google Fonts 에서 읽는다. 못 읽으면 시스템 한글 글꼴로 떨어진다.
"""
from __future__ import annotations

from html import escape

from .drama import Scene, Script
from .relmap import GROUP, NODE

STYLES = {"screenplay": "A. 시나리오 원고", "chat": "B. 메신저 대화", "webtoon": "C. 웹툰 컷",
          "novel": "D. 소설 문단", "stage": "E. 무대·방송 자막"}

FONTS = {
    "screenplay": "Nanum+Myeongjo:wght@400;700;800&family=Nanum+Gothic:wght@400;700",
    "chat": "Noto+Sans+KR:wght@400;500;700",
    "webtoon": "Do+Hyeon&family=Jua&family=Gaegu:wght@400;700",
    "novel": "Gowun+Batang:wght@400;700&family=Nanum+Myeongjo:wght@800",
    "stage": "Nanum+Gothic:wght@400;700;800&family=Song+Myung",
}

# 판정 → (짧은 이름, 색)
VERDICT = {"차단": ("차단", "#d64541"), "침해": ("침해 해당", "#2a6fdb"), "조건부": ("조건부 허용", "#d4880f")}


def _kind(x: Scene) -> str | None:
    if x.decision == "차단":
        return "차단"
    if "침해에 해당" in x.caption:
        return "침해"
    if x.decision == "조건부 허용":
        return "조건부"
    return None


def _color(actor: str) -> str:
    return GROUP[NODE.get(actor, ("school",))[0]]


def _short(actor: str) -> str:
    return NODE.get(actor, (None, None, actor))[2]


def _cap(x: Scene) -> str:
    """'컴플라이언스: ' 머리말을 뗀 판정 문구."""
    return escape(x.caption.split(": ", 1)[-1])


def _unhandled(x: Scene) -> str:
    return escape("아무도 챙기지 않은 절차: " + ", ".join(x.unhandled)) if x.unhandled else ""


def _eun(word: str) -> str:
    """받침이 있으면 '은', 없으면 '는'."""
    ch = word.strip()[-1:]
    return "은" if ch and "가" <= ch <= "힣" and (ord(ch) - 0xAC00) % 28 else "는"


def _font_link(style: str) -> str:
    return f'<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family={FONTS[style]}&display=swap">'


# ── A. 시나리오 원고 ─────────────────────────────────────────
def _screenplay(sc: Script) -> str:
    css = """
.sp{font-family:'Nanum Myeongjo',serif;background:#fbfaf6;color:#1d1b18;max-width:760px;margin:0 auto;
 padding:44px 56px 40px;border:1px solid #e4dfd3;box-shadow:0 2px 14px rgba(0,0,0,.07);line-height:1.75}
.sp h1{font-weight:800;font-size:26px;text-align:center;margin:0 0 6px}
.sp .log{text-align:center;color:#6b655a;font-size:14px;margin-bottom:26px}
.sp .cast{font-family:'Nanum Gothic',sans-serif;font-size:13px;border-top:1px solid #d9d2c3;border-bottom:1px solid #d9d2c3;
 padding:10px 0;margin-bottom:28px;color:#4a463f}
.sp .cast b{margin-right:6px}.sp .cast span{display:inline-block;margin-right:18px}
.sp h2{font-family:'Nanum Gothic',sans-serif;font-size:14px;letter-spacing:.3em;text-align:center;color:#8a8170;margin:34px 0 18px}
.sp .scene{position:relative;padding-left:0;margin-bottom:22px}
.sp .no{position:absolute;left:-46px;top:0;font-family:'Nanum Gothic';font-weight:700;font-size:13px;color:#a39a87}
.sp .head{font-family:'Nanum Gothic',sans-serif;font-weight:800;font-size:15px;text-transform:uppercase;border-bottom:1px dashed #d9d2c3;padding-bottom:2px}
.sp .dir{color:#5c574d;font-style:italic;margin:6px 0 8px 0;font-size:15px}
.sp .who{text-align:center;font-weight:800;font-size:15px;letter-spacing:.12em;margin-top:4px}
.sp .line{margin:0 90px;text-align:left;font-size:16.5px}
.sp .ex{color:#a39a87;font-size:11px;font-family:'Nanum Gothic';margin-left:4px}
.sp .sup{font-family:'Nanum Gothic',sans-serif;font-size:13px;margin:10px 90px 0;padding:4px 10px;border-left:3px solid;background:#fff}
.sp .end{border-top:1px solid #d9d2c3;margin-top:30px;padding-top:14px;font-size:15px}
.sp .fin{text-align:right;font-family:'Nanum Gothic';font-weight:800;letter-spacing:.3em;color:#8a8170;margin-top:18px}
"""
    out = [f'<div class="sp"><h1>{escape(sc.title)}</h1><div class="log">{escape(sc.logline)}</div>',
           '<div class="cast"><b>등장인물</b>' + "".join(f"<span>{escape(n)}</span>" for n, _ in sc.cast) + "</div>"]
    for act, scenes in sc.acts:
        out.append(f"<h2>{escape(act)}</h2>")
        for x in scenes:
            k = _kind(x)
            sup = (f'<div class="sup" style="border-color:{VERDICT[k][1]};color:{VERDICT[k][1]}">자막 — {_cap(x)}</div>'
                   if k else "")
            if x.unhandled:
                sup += f'<div class="sup" style="border-color:#8a8170;color:#5c574d">자막 — {_unhandled(x)}</div>'
            out.append(f'<div class="scene"><div class="no">S#{x.no}</div><div class="head">{escape(x.place)}</div>'
                       f'<div class="dir">({escape(x.direction)})</div><div class="who">{escape(x.actor)}</div>'
                       f'<div class="line">{escape(x.line)}</div>{sup}</div>')
    out.append(f'<div class="end"><b>에필로그.</b> {escape(sc.ending)}</div><div class="fin">— 끝 —</div></div>')
    return f"<style>{css}</style>" + "".join(out)


# ── B. 메신저 대화 ───────────────────────────────────────────
def _chat(sc: Script) -> str:
    css = """
.ch{font-family:'Noto Sans KR',sans-serif;background:#eef1f6;max-width:520px;margin:0 auto;border-radius:18px;
 padding:0 0 18px;color:#1f2430;overflow:hidden;border:1px solid #dde2ea}
.ch .top{background:#fff;padding:14px 18px;border-bottom:1px solid #e3e7ee}
.ch .top b{font-size:15px}.ch .top div{font-size:12px;color:#7a8394;margin-top:2px}
.ch .day{text-align:center;margin:18px 0 6px}.ch .day span{background:#c9d1de;color:#fff;font-size:12px;padding:3px 12px;border-radius:12px}
.ch .row{display:flex;gap:8px;padding:6px 14px;align-items:flex-start}
.ch .row.me{flex-direction:row-reverse}
.ch .av{width:36px;height:36px;border-radius:50%;color:#fff;font-weight:700;font-size:13px;display:flex;align-items:center;justify-content:center;flex:none}
.ch .nm{font-size:12px;color:#5d6678;margin:0 0 3px 2px}.ch .me .nm{text-align:right;margin-right:2px}
.ch .bb{background:#fff;padding:9px 13px;border-radius:4px 16px 16px 16px;font-size:14.5px;line-height:1.55;max-width:330px;box-shadow:0 1px 1px rgba(0,0,0,.04)}
.ch .me .bb{background:#2a6fdb;color:#fff;border-radius:16px 4px 16px 16px}
.ch .meta{font-size:11px;color:#8b93a3;margin-top:3px}.ch .me .meta{text-align:right}
.ch .act{font-size:12px;color:#5d6678;margin:2px 0 4px 2px}
.ch .sys{text-align:center;margin:6px 0}.ch .sys span{display:inline-block;font-size:12.5px;padding:5px 12px;border-radius:12px;color:#fff;max-width:420px}
.ch .end{margin:16px 16px 0;background:#fff;border-radius:12px;padding:12px 14px;font-size:13.5px;line-height:1.6;color:#3a4252}
"""
    out = [f'<div class="ch"><div class="top"><b>{escape(sc.title)}</b><div>{len(sc.cast)}명 · {escape(sc.logline)}</div></div>']
    for act, scenes in sc.acts:
        out.append(f'<div class="day"><span>{escape(act)}</span></div>')
        for x in scenes:
            me = x.actor == "피해 교원"
            c = _color(x.actor)
            out.append(f'<div class="row{" me" if me else ""}"><div class="av" style="background:{c}">{escape(_short(x.actor)[:2])}</div>'
                       f'<div><div class="nm">{escape(x.actor)} · {escape(x.place)}</div>'
                       f'<div class="bb">{escape(x.line)}</div><div class="meta">S#{x.no} · {escape(x.direction)}</div></div></div>')
            k = _kind(x)
            if k:
                out.append(f'<div class="sys"><span style="background:{VERDICT[k][1]}">⚖ {_cap(x)}</span></div>')
            if x.unhandled:
                out.append(f'<div class="sys"><span style="background:#7f8c8d">{_unhandled(x)}</span></div>')
    out.append(f'<div class="end"><b>에필로그</b><br>{escape(sc.ending)}</div></div>')
    return f"<style>{css}</style>" + "".join(out)


# ── C. 웹툰 컷 ──────────────────────────────────────────────
def _webtoon(sc: Script) -> str:
    css = """
.wt{font-family:'Jua',sans-serif;background:#fff;max-width:560px;margin:0 auto;padding:22px 18px;color:#111}
.wt h1{font-family:'Do Hyeon',sans-serif;font-size:30px;margin:0;text-align:center;line-height:1.2}
.wt .log{font-family:'Gaegu',cursive;font-size:19px;font-weight:700;text-align:center;color:#555;margin:4px 0 18px}
.wt h2{font-family:'Do Hyeon';font-size:22px;background:#111;color:#fff;display:inline-block;padding:2px 14px;transform:rotate(-1.5deg);margin:22px 0 10px}
.wt .cut{position:relative;border:3px solid #111;border-radius:4px;margin:0 0 14px;padding:14px 16px 16px;min-height:120px;
 background:linear-gradient(180deg,#fff 0,#fff 60%,var(--tint) 100%)}
.wt .place{position:absolute;top:-3px;left:-3px;background:#ffe14d;border:3px solid #111;font-family:'Do Hyeon';font-size:14px;padding:1px 8px}
.wt .no{position:absolute;top:6px;right:10px;font-family:'Do Hyeon';color:#bbb;font-size:13px}
.wt .nar{font-family:'Jua';font-size:14.5px;color:#333;margin:22px 0 10px;background:#fffbe0;border:2px solid #111;padding:4px 10px;display:inline-block;max-width:92%}
.wt .who{display:flex;align-items:flex-end;gap:10px}
.wt .face{width:54px;height:54px;border-radius:50%;border:3px solid #111;color:#fff;font-family:'Do Hyeon';font-size:15px;display:flex;align-items:center;justify-content:center;flex:none}
.wt .bal{position:relative;background:#fff;border:3px solid #111;border-radius:22px;padding:10px 16px;font-size:18px;line-height:1.45}
.wt .bal:before{content:'';position:absolute;left:-14px;bottom:12px;border:8px solid transparent;border-right:12px solid #111}
.wt .shout{border-radius:6px;font-family:'Do Hyeon';font-size:20px;background:#fff0f0}
.wt .stamp{position:absolute;right:14px;bottom:10px;font-family:'Do Hyeon';font-size:22px;border:4px solid;padding:0 10px;border-radius:6px;transform:rotate(-8deg);background:rgba(255,255,255,.85)}
.wt .note{font-family:'Jua';font-size:14px;margin-top:10px}
.wt .end{border:3px solid #111;background:#111;color:#fff;padding:14px 16px;font-family:'Jua';font-size:16px;line-height:1.6;margin-top:10px}
"""
    out = [f'<div class="wt"><h1>{escape(sc.title)}</h1><div class="log">{escape(sc.logline)}</div>']
    for act, scenes in sc.acts:
        out.append(f"<h2>{escape(act)}</h2>")
        for x in scenes:
            c, k = _color(x.actor), _kind(x)
            shout = x.actor == "교권보호국 요원" or "폭언" in x.direction or x.decision == "차단"
            stamp = (f'<div class="stamp" style="color:{VERDICT[k][1]};border-color:{VERDICT[k][1]}">{VERDICT[k][0]}</div>'
                     if k else "")
            note = f'<div class="note" style="color:{VERDICT[k][1]}">※ {_cap(x)}</div>' if k else ""
            if x.unhandled:
                note += f'<div class="note" style="color:#666">※ {_unhandled(x)}</div>'
            out.append(f'<div class="cut" style="--tint:{c}22"><div class="place">{escape(x.place)}</div><div class="no">#{x.no}</div>'
                       f'<div class="nar">{escape(x.direction)}</div><div class="who"><div class="face" style="background:{c}">'
                       f'{escape(_short(x.actor)[:2])}</div><div class="bal{" shout" if shout else ""}">{escape(x.line)}</div></div>'
                       f"{note}{stamp}</div>")
    out.append(f'<div class="end">에필로그 — {escape(sc.ending)}</div></div>')
    return f"<style>{css}</style>" + "".join(out)


# ── D. 소설 문단 ─────────────────────────────────────────────
def _novel(sc: Script) -> str:
    css = """
.nv{font-family:'Gowun Batang',serif;background:#fdfbf7;color:#2b2722;max-width:640px;margin:0 auto;padding:46px 50px;line-height:2;font-size:16.5px;
 border:1px solid #ece6da}
.nv h1{font-family:'Nanum Myeongjo';font-weight:800;font-size:28px;text-align:center;margin:0 0 4px;line-height:1.4}
.nv .log{text-align:center;color:#8a7f6e;font-size:14px;margin-bottom:24px}
.nv h2{text-align:center;font-size:15px;font-weight:700;color:#8a7f6e;letter-spacing:.25em;margin:34px 0 10px}
.nv h2:before,.nv h2:after{content:'❦';margin:0 10px;color:#c7b99f}
.nv p{margin:0 0 10px;text-indent:1em;text-align:justify}
.nv p.first{text-indent:0}.nv p.first:first-letter{font-family:'Nanum Myeongjo';font-weight:800;float:left;font-size:52px;line-height:1;margin:6px 8px 0 0;color:#7a5c3a}
.nv .q{color:#111}.nv .sp{color:#7a5c3a;font-weight:700}
.nv .aside{font-size:13.5px;line-height:1.6;color:var(--c);border-top:1px solid var(--c);border-bottom:1px solid var(--c);margin:6px 30px 16px;padding:5px 0;text-align:center}
.nv .end{margin-top:30px;font-style:italic;color:#5a5247;text-align:center}
"""
    out = [f'<div class="nv"><h1>{escape(sc.title)}</h1><div class="log">{escape(sc.logline)}</div>']
    for act, scenes in sc.acts:
        out.append(f"<h2>{escape(act)}</h2>")
        for i, x in enumerate(scenes):
            d = x.direction.rstrip(".")
            out.append(f'<p class="{"first" if i == 0 else ""}">{escape(x.place)}. <span class="sp">{escape(x.actor)}</span>{_eun(x.actor)} '
                       f'{escape(d)}. <span class="q">“{escape(x.line)}”</span></p>')
            k = _kind(x)
            if k:
                out.append(f'<div class="aside" style="--c:{VERDICT[k][1]}">{_cap(x)}</div>')
            if x.unhandled:
                out.append(f'<div class="aside" style="--c:#8a7f6e">{_unhandled(x)}</div>')
    out.append(f'<div class="end">{escape(sc.ending)}</div></div>')
    return f"<style>{css}</style>" + "".join(out)


# ── E. 무대·방송 자막 ────────────────────────────────────────
def _stage(sc: Script) -> str:
    css = """
.sg{font-family:'Nanum Gothic',sans-serif;background:radial-gradient(ellipse at top,#2a2f3d 0,#12141a 70%);color:#eef0f4;max-width:720px;margin:0 auto;
 padding:34px 30px;border-radius:10px}
.sg h1{font-family:'Song Myung',serif;font-size:32px;text-align:center;margin:0;font-weight:400;letter-spacing:.04em}
.sg .log{text-align:center;color:#9aa3b5;font-size:13.5px;margin:6px 0 22px}
.sg .cast{display:flex;flex-wrap:wrap;gap:6px;justify-content:center;margin-bottom:12px}
.sg .cast span{font-size:12px;border:1px solid;border-radius:14px;padding:2px 10px}
.sg h2{font-family:'Song Myung';font-weight:400;font-size:20px;color:#f5d38a;margin:28px 0 12px;display:flex;align-items:center;gap:12px}
.sg h2:after{content:'';flex:1;height:1px;background:linear-gradient(90deg,#f5d38a66,transparent)}
.sg .card{background:#1c2029;border:1px solid #2e3442;border-left:4px solid var(--c);border-radius:8px;margin-bottom:12px;overflow:hidden}
.sg .bar{display:flex;justify-content:space-between;font-size:12px;color:#8e97a8;padding:8px 14px 0}
.sg .bar b{color:#cfd5e1;font-weight:800}
.sg .dir{font-size:13.5px;color:#9aa3b5;padding:4px 14px}
.sg .line{padding:6px 14px 12px;font-size:17px;line-height:1.55}
.sg .line b{color:var(--c);margin-right:8px;font-weight:800}
.sg .sub{font-size:14px;font-weight:700;padding:7px 14px;color:#fff;letter-spacing:.02em}
.sg .end{margin-top:22px;border:1px solid #f5d38a55;border-radius:8px;padding:14px 16px;color:#e7e1d0;font-size:14.5px;line-height:1.7}
.sg .end b{font-family:'Song Myung';font-weight:400;color:#f5d38a;font-size:17px;display:block;margin-bottom:4px}
"""
    out = [f'<div class="sg"><h1>{escape(sc.title)}</h1><div class="log">{escape(sc.logline)}</div><div class="cast">'
           + "".join(f'<span style="color:{_color(n)};border-color:{_color(n)}">{escape(n)}</span>' for n, _ in sc.cast)
           + "</div>"]
    for act, scenes in sc.acts:
        out.append(f"<h2>{escape(act)}</h2>")
        for x in scenes:
            c, k = _color(x.actor), _kind(x)
            sub = f'<div class="sub" style="background:{VERDICT[k][1]}">⚖ {_cap(x)}</div>' if k else ""
            if x.unhandled:
                sub += f'<div class="sub" style="background:#4b5263">{_unhandled(x)}</div>'
            out.append(f'<div class="card" style="--c:{c}"><div class="bar"><b>S#{x.no}</b><span>{escape(x.place)}</span></div>'
                       f'<div class="dir">{escape(x.direction)}</div><div class="line"><b>{escape(x.actor)}</b>{escape(x.line)}</div>{sub}</div>')
    out.append(f'<div class="end"><b>에필로그</b>{escape(sc.ending)}</div></div>')
    return f"<style>{css}</style>" + "".join(out)


_RENDER = {"screenplay": _screenplay, "chat": _chat, "webtoon": _webtoon, "novel": _novel, "stage": _stage}


def html(sc: Script, style: str = "screenplay") -> str:
    return _font_link(style) + _RENDER[style](sc)
