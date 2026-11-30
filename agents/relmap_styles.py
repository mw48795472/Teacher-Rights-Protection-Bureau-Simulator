"""인물관계도 인물 그림의 시안 (이모지 대신 쓸 4가지 스타일).

- icon     : 선 아이콘 (흰 동그라미 + 무리 색 선 아이콘)
- initials : 이니셜 배지 (무리 색으로 꽉 찬 동그라미 + 흰 글자)
- avatar   : 역할 색 아바타 (무리 색 바탕에 흰 실루엣 + 역할 표시 작은 배지)
- illust   : 일러스트 캐릭터 (얼굴·머리·옷을 그린 납작한 그림)

node(style, role, x, y, r, color, kid) 는 동그라미와 그 안의 그림을 SVG 조각으로 돌려준다.
"""
from __future__ import annotations

STYLES = {"emoji": "이모지 (지금)", "icon": "A. 선 아이콘", "initials": "B. 이니셜 배지",
          "avatar": "C. 역할 색 아바타", "illust": "D. 일러스트 캐릭터"}

# ── 24×24 선 아이콘 (stroke=currentColor). F(...) 는 채움 요소 ──
_P = 'fill="currentColor" stroke="none"'
ICON = {
    "teacher": f'<circle cx="8" cy="9" r="3"/><path d="M2 21c0-3.3 2.7-6 6-6s6 2.7 6 6"/>'
               f'<rect x="13" y="3" width="9" height="7" rx="1"/><path d="M11.5 14l4-4"/>',
    "parent": f'<circle cx="8" cy="9" r="3"/><path d="M2 21c0-3.3 2.7-6 6-6s6 2.7 6 6"/>'
              f'<path d="M14 2.5h8v6h-4l-2.5 2v-2H14z"/><path d="M18 4v2.2"/><circle cx="18" cy="7.4" r=".6" {_P}/>',
    "school": '<path d="M3 21h18M5 21V10l7-5 7 5v11M10 21v-5h4v5M12 5V2h3"/><circle cx="12" cy="10.5" r="1.5"/>',
    "phone": '<path d="M21 16.5v3a2 2 0 0 1-2.2 2A18 18 0 0 1 2.5 5.2 2 2 0 0 1 4.5 3h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 '
             '2.6a2 2 0 0 1-.5 2.1L8.4 10.7a15 15 0 0 0 5 5l1.3-1.3a2 2 0 0 1 2.1-.5c.8.3 1.7.6 2.6.7a2 2 0 0 1 1.6 2z"/>',
    "staff": '<circle cx="12" cy="7" r="4"/><path d="M4 22c0-4.4 3.6-8 8-8s8 3.6 8 8"/>'
             f'<path d="M12 14.5l-1.4 1.8 1.4 4.7 1.4-4.7z" {_P}/>',
    "law": '<path d="M12 3v17M7.5 21h9M4 7h16M6 7l-3 6.5a3 3 0 0 0 6 0zM18 7l-3 6.5a3 3 0 0 0 6 0z"/>',
    "counsel": '<path d="M21 11.5a8.5 8 0 0 1-12.3 7.2L3.5 20.5l1.8-4.6A8.5 8 0 1 1 21 11.5z"/>'
               f'<circle cx="8.5" cy="11.5" r="1" {_P}/><circle cx="12.5" cy="11.5" r="1" {_P}/>'
               f'<circle cx="16.5" cy="11.5" r="1" {_P}/>',
    "gov": '<path d="M3 21h18M4.5 18h15M6 18v-7M10 18v-7M14 18v-7M18 18v-7M3 10.5L12 4l9 6.5z"/>',
    "committee": '<path d="M3 6.5a1 1 0 0 1 1-1h5l2 2h9a1 1 0 0 1 1 1V19a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1z"/>'
                 '<path d="M8.5 13.5l2.5 2.5 4.5-4.5"/>',
    "police": '<path d="M12 2.5l8 3v6c0 4.8-3.4 8.6-8 10.5-4.6-1.9-8-5.7-8-10.5v-6z"/>'
              f'<path d="M12 7.5l1.3 2.6 2.8.4-2 2 .5 2.8-2.6-1.4-2.6 1.4.5-2.8-2-2 2.8-.4z" {_P}/>',
    "center": '<path d="M4 21V5a1 1 0 0 1 1-1h14a1 1 0 0 1 1 1v16M2 21h20M12 7.5v6M9 10.5h6M10 21v-4h4v4"/>',
    "office": '<path d="M6 2.5h8.5L19 7v13.5a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1v-17a1 1 0 0 1 1-1z"/>'
              '<path d="M14 2.5V7.5h5M8.5 12.5h7M8.5 16.5h5"/>',
    "agent": '<path d="M3.5 9.5h17M7 9.5l1.2-5.5h7.6L17 9.5M10 18.5h4"/>'
             f'<path d="M5 12.5h6v1.3a3 3 0 0 1-6 0zM13 12.5h6v1.3a3 3 0 0 1-6 0z" {_P}/><path d="M11 13h2"/>',
    "kidA": '<circle cx="12" cy="8.5" r="3.8"/><path d="M5.5 21.5c0-3.6 2.9-6.5 6.5-6.5s6.5 2.9 6.5 6.5"/>'
            '<path d="M10 5.2c.6-1.4 2.6-2 4-.6"/>',
    "kidB": '<circle cx="12" cy="9" r="3.8"/><path d="M5.5 21.5c0-3.6 2.9-6.5 6.5-6.5s6.5 2.9 6.5 6.5"/>'
            '<path d="M8.2 7.4a3.8 3.8 0 0 1 7.6 0zM15.8 7.4h3"/>',
    "kids": '<circle cx="7.5" cy="8.5" r="2.8"/><circle cx="16.5" cy="8.5" r="2.8"/>'
            '<path d="M2 20c0-3 2.5-5.5 5.5-5.5S13 17 13 20M11 20c0-3 2.5-5.5 5.5-5.5S22 17 22 20"/>',
}
ROLE_ICON = {"피해 교원": "teacher", "학부모": "parent", "학교장": "school", "교권보호 119": "phone",
             "상근 전담관": "staff", "비상근 전담관(법률)": "law", "비상근 전담관(상담)": "counsel", "교육감": "gov",
             "지역교권보호위원회": "committee", "수사기관": "police", "지역교권보호지원센터": "center",
             "교육지원청 담당자": "office", "교권보호국 요원": "agent", "학생 A": "kidA", "학생 B": "kidB",
             "반 친구들": "kids"}
INITIALS = {"피해 교원": "교사", "학부모": "학부모", "학교장": "교장", "교권보호 119": "119", "상근 전담관": "전담",
            "비상근 전담관(법률)": "법률", "비상근 전담관(상담)": "상담", "교육감": "교육감",
            "지역교권보호위원회": "교보위", "수사기관": "경찰", "지역교권보호지원센터": "센터",
            "교육지원청 담당자": "지원청", "교권보호국 요원": "요원", "학생 A": "A", "학생 B": "B", "반 친구들": "친구"}
# 사람인 역할 (아바타·일러스트에서 실루엣/얼굴로 그림). 나머지는 기관이라 아이콘으로.
PEOPLE = {"피해 교원", "학부모", "학교장", "상근 전담관", "비상근 전담관(법률)", "비상근 전담관(상담)", "교육감",
          "교권보호국 요원", "학생 A", "학생 B", "반 친구들"}


def icon(name: str, x: float, y: float, size: float, color: str, width: float = 1.8) -> str:
    s = size / 24
    return (f'<g transform="translate({x - size / 2:.1f},{y - size / 2:.1f}) scale({s:.3f})" color="{color}" '
            f'fill="none" stroke="currentColor" stroke-width="{width}" stroke-linecap="round" '
            f'stroke-linejoin="round">{ICON[name]}</g>')


def _ring(x, y, r, stroke, fill, fill_op, width, kid):
    dash = ' stroke-dasharray="5 4"' if kid else ""
    return (f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" fill-opacity="{fill_op}" stroke="{stroke}" '
            f'stroke-width="{width}"{dash}/>')


# ── D. 일러스트 캐릭터 ──
SKIN, SKIN2 = "#f6d2b5", "#efc19e"
CHAR = {  # 역할 → (머리 모양, 머리 색, 옷 색, 표정, 소품)
    "피해 교원": ("long", "#4a3222", "#2a6fdb", "smile", ("glasses",)),
    "학부모": ("short", "#2d2d2d", "#d64541", "angry", ()),
    "학교장": ("bald", "#9aa0a6", "#7f8c8d", "smile", ("glasses", "tie")),
    "상근 전담관": ("side", "#3b2a20", "#8b5cf6", "smile", ("tie",)),
    "비상근 전담관(법률)": ("side", "#1f1f1f", "#6d4bd1", "neutral", ("glasses", "tie")),
    "비상근 전담관(상담)": ("bun", "#5a3a28", "#a78bfa", "smile", ("headset",)),
    "교육감": ("bald", "#b8bcc2", "#5b3fb5", "smile", ("tie",)),
    "교권보호국 요원": ("short", "#111111", "#2c2c34", "neutral", ("shades", "tie")),
    "학생 A": ("spiky", "#3a2a1e", "#e84393", "frown", ()),
    "학생 B": ("cap", "#e84393", "#f78fb3", "neutral", ()),
}


def _face(cx, cy, s, hair, hair_c, shirt, mood, acc):
    """얼굴 하나. s 는 머리 반지름. 몸통은 아래쪽으로 (동그라미 clip 안에서 잘린다)."""
    o = []
    # 몸통·목
    o.append(f'<path d="M{cx - s * 1.9:.1f},{cy + s * 3.2:.1f} Q{cx - s * 1.9:.1f},{cy + s * 1.15:.1f} {cx},{cy + s * 1.15:.1f} '
             f'Q{cx + s * 1.9:.1f},{cy + s * 1.15:.1f} {cx + s * 1.9:.1f},{cy + s * 3.2:.1f}z" fill="{shirt}"/>')
    o.append(f'<path d="M{cx - s * .32:.1f},{cy + s * .7:.1f} v{s * .45:.1f} l{s * .32:.1f},{s * .3:.1f} '
             f'l{s * .32:.1f},{-s * .3:.1f} v{-s * .45:.1f}z" fill="{SKIN2}"/>')
    if "tie" in acc:
        o.append(f'<path d="M{cx},{cy + s * 1.2:.1f} l{-s * .2:.1f},{s * .3:.1f} l{s * .2:.1f},{s * .9:.1f} '
                 f'l{s * .2:.1f},{-s * .9:.1f}z" fill="#1d1d1f" opacity=".85"/>')
    # 머리 뒤쪽 (긴 머리·쪽머리)
    if hair == "long":
        o.append(f'<path d="M{cx - s * 1.1:.1f},{cy - s * .1:.1f} Q{cx - s * 1.25:.1f},{cy + s * 1.3:.1f} {cx - s * .6:.1f},{cy + s * 1.35:.1f} '
                 f'L{cx + s * .6:.1f},{cy + s * 1.35:.1f} Q{cx + s * 1.25:.1f},{cy + s * 1.3:.1f} {cx + s * 1.1:.1f},{cy - s * .1:.1f}z" fill="{hair_c}"/>')
    if hair == "bun":
        o.append(f'<circle cx="{cx}" cy="{cy - s * 1.05:.1f}" r="{s * .45:.1f}" fill="{hair_c}"/>')
    # 귀·얼굴
    o.append(f'<circle cx="{cx - s:.1f}" cy="{cy + s * .1:.1f}" r="{s * .2:.1f}" fill="{SKIN2}"/>'
             f'<circle cx="{cx + s:.1f}" cy="{cy + s * .1:.1f}" r="{s * .2:.1f}" fill="{SKIN2}"/>')
    o.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{s:.1f}" ry="{s * 1.05:.1f}" fill="{SKIN}"/>')
    # 앞머리
    top = cy - s * 1.05
    if hair in ("long", "short", "side", "bun", "spiky"):
        if hair == "side":
            d = (f'M{cx - s * 1.02:.1f},{cy - s * .05:.1f} Q{cx - s * 1.1:.1f},{top - s * .2:.1f} {cx},{top - s * .12:.1f} '
                 f'Q{cx + s * 1.1:.1f},{top - s * .2:.1f} {cx + s * 1.02:.1f},{cy - s * .05:.1f} '
                 f'Q{cx + s * .5:.1f},{cy - s * .75:.1f} {cx - s * .2:.1f},{cy - s * .6:.1f} '
                 f'Q{cx - s * .7:.1f},{cy - s * .55:.1f} {cx - s * 1.02:.1f},{cy - s * .05:.1f}z')
        elif hair == "spiky":
            d = (f'M{cx - s * 1.02:.1f},{cy - s * .1:.1f} L{cx - s * .9:.1f},{top - s * .05:.1f} L{cx - s * .45:.1f},{top + s * .05:.1f} '
                 f'L{cx - s * .2:.1f},{top - s * .35:.1f} L{cx + s * .15:.1f},{top + s * .02:.1f} L{cx + s * .55:.1f},{top - s * .3:.1f} '
                 f'L{cx + s * .7:.1f},{top + s * .1:.1f} L{cx + s * 1.05:.1f},{top + s * .05:.1f} L{cx + s * 1.02:.1f},{cy - s * .1:.1f} '
                 f'Q{cx},{cy - s * .5:.1f} {cx - s * 1.02:.1f},{cy - s * .1:.1f}z')
        else:
            d = (f'M{cx - s * 1.03:.1f},{cy + (s * .2 if hair == "long" else -s * .05):.1f} '
                 f'Q{cx - s * 1.1:.1f},{top - s * .25:.1f} {cx},{top - s * .15:.1f} '
                 f'Q{cx + s * 1.1:.1f},{top - s * .25:.1f} {cx + s * 1.03:.1f},{cy + (s * .2 if hair == "long" else -s * .05):.1f} '
                 f'Q{cx + s * .9:.1f},{cy - s * .5:.1f} {cx + s * .3:.1f},{cy - s * .55:.1f} '
                 f'Q{cx - s * .1:.1f},{cy - s * .25:.1f} {cx - s * .55:.1f},{cy - s * .5:.1f} '
                 f'Q{cx - s * .95:.1f},{cy - s * .45:.1f} {cx - s * 1.03:.1f},{cy + (s * .2 if hair == "long" else -s * .05):.1f}z')
        o.append(f'<path d="{d}" fill="{hair_c}"/>')
    elif hair == "bald":
        o.append(f'<path d="M{cx - s * 1.02:.1f},{cy + s * .05:.1f} Q{cx - s * 1.05:.1f},{cy - s * .55:.1f} {cx - s * .7:.1f},{cy - s * .7:.1f} '
                 f'L{cx - s * .78:.1f},{cy + s * .05:.1f}zM{cx + s * 1.02:.1f},{cy + s * .05:.1f} Q{cx + s * 1.05:.1f},{cy - s * .55:.1f} '
                 f'{cx + s * .7:.1f},{cy - s * .7:.1f} L{cx + s * .78:.1f},{cy + s * .05:.1f}z" fill="{hair_c}"/>')
    elif hair == "cap":
        o.append(f'<path d="M{cx - s * 1.05:.1f},{cy - s * .3:.1f} Q{cx - s:.1f},{top - s * .25:.1f} {cx},{top - s * .2:.1f} '
                 f'Q{cx + s:.1f},{top - s * .25:.1f} {cx + s * 1.05:.1f},{cy - s * .3:.1f}z" fill="{hair_c}"/>'
                 f'<path d="M{cx + s * .3:.1f},{cy - s * .3:.1f} h{s * 1.25:.1f} q{s * .1:.1f},{s * .2:.1f} -{s * .2:.1f},{s * .25:.1f} '
                 f'h-{s * 1.05:.1f}z" fill="{hair_c}"/><path d="M{cx - s * .95:.1f},{cy - s * .38:.1f} H{cx + s * .95:.1f}" stroke="#fff" '
                 f'stroke-width="{s * .08:.2f}" opacity=".6"/>')
    # 눈·눈썹
    ey = cy + s * .08
    ex = s * .38
    if "shades" in acc:
        o.append(f'<path d="M{cx - s * .82:.1f},{ey - s * .2:.1f} h{s * 1.64:.1f} v{s * .12:.1f} '
                 f'l-{s * .08:.1f},{s * .25:.1f} a{s * .25:.1f},{s * .22:.1f} 0 0 1 -{s * .52:.1f},0 l-{s * .1:.1f},-{s * .2:.1f} '
                 f'h-{s * .24:.1f} l-{s * .1:.1f},{s * .2:.1f} a{s * .25:.1f},{s * .22:.1f} 0 0 1 -{s * .52:.1f},0 z" fill="#111"/>')
    else:
        for sx in (-1, 1):
            o.append(f'<ellipse cx="{cx + sx * ex:.1f}" cy="{ey:.1f}" rx="{s * .1:.2f}" ry="{s * .13:.2f}" fill="#2b2118"/>')
        bw = s * .08
        if mood == "angry":
            o.append(f'<path d="M{cx - s * .62:.1f},{ey - s * .42:.1f} L{cx - s * .16:.1f},{ey - s * .22:.1f}'
                     f'M{cx + s * .62:.1f},{ey - s * .42:.1f} L{cx + s * .16:.1f},{ey - s * .22:.1f}" '
                     f'stroke="#2b2118" stroke-width="{bw * 1.4:.2f}" stroke-linecap="round"/>')
        elif mood == "frown":
            o.append(f'<path d="M{cx - s * .58:.1f},{ey - s * .3:.1f} L{cx - s * .2:.1f},{ey - s * .4:.1f}'
                     f'M{cx + s * .58:.1f},{ey - s * .3:.1f} L{cx + s * .2:.1f},{ey - s * .4:.1f}" '
                     f'stroke="#2b2118" stroke-width="{bw:.2f}" stroke-linecap="round"/>')
        if "glasses" in acc:
            o.append(f'<g fill="none" stroke="#333" stroke-width="{s * .07:.2f}"><circle cx="{cx - ex:.1f}" cy="{ey:.1f}" '
                     f'r="{s * .27:.2f}"/><circle cx="{cx + ex:.1f}" cy="{ey:.1f}" r="{s * .27:.2f}"/>'
                     f'<path d="M{cx - ex + s * .27:.1f},{ey:.1f} H{cx + ex - s * .27:.1f}"/></g>')
    # 볼·입
    if mood == "smile":
        o.append(f'<circle cx="{cx - s * .6:.1f}" cy="{ey + s * .35:.1f}" r="{s * .14:.2f}" fill="#f19a8e" opacity=".55"/>'
                 f'<circle cx="{cx + s * .6:.1f}" cy="{ey + s * .35:.1f}" r="{s * .14:.2f}" fill="#f19a8e" opacity=".55"/>')
    my = cy + s * .55
    mouth = {"smile": f'M{cx - s * .28:.1f},{my - s * .05:.1f} Q{cx},{my + s * .25:.1f} {cx + s * .28:.1f},{my - s * .05:.1f}',
             "angry": f'M{cx - s * .3:.1f},{my + s * .12:.1f} Q{cx},{my - s * .15:.1f} {cx + s * .3:.1f},{my + s * .12:.1f}',
             "frown": f'M{cx - s * .22:.1f},{my + s * .08:.1f} Q{cx},{my - s * .08:.1f} {cx + s * .22:.1f},{my + s * .08:.1f}',
             "neutral": f'M{cx - s * .2:.1f},{my + s * .02:.1f} H{cx + s * .2:.1f}'}[mood]
    o.append(f'<path d="{mouth}" fill="none" stroke="#7a3b2e" stroke-width="{s * .09:.2f}" stroke-linecap="round"/>')
    if "headset" in acc:
        o.append(f'<path d="M{cx - s * 1.08:.1f},{cy + s * .1:.1f} A{s * 1.1:.1f},{s * 1.15:.1f} 0 0 1 {cx + s * 1.08:.1f},{cy + s * .1:.1f}" '
                 f'fill="none" stroke="#333" stroke-width="{s * .13:.2f}"/>'
                 f'<rect x="{cx - s * 1.25:.1f}" y="{cy - s * .1:.1f}" width="{s * .35:.1f}" height="{s * .5:.1f}" rx="{s * .1:.1f}" fill="#333"/>'
                 f'<rect x="{cx + s * .9:.1f}" y="{cy - s * .1:.1f}" width="{s * .35:.1f}" height="{s * .5:.1f}" rx="{s * .1:.1f}" fill="#333"/>'
                 f'<path d="M{cx - s * 1.05:.1f},{cy + s * .4:.1f} Q{cx - s * .9:.1f},{cy + s * .85:.1f} {cx - s * .35:.1f},{cy + s * .75:.1f}" '
                 f'fill="none" stroke="#333" stroke-width="{s * .08:.2f}"/>')
    return "".join(o)


def node(style: str, role: str, x: float, y: float, r: float, color: str, kid: bool, big: bool, uid: str) -> str:
    w = 3 if big else 2
    if style == "icon":
        return _ring(x, y, r, color, "#ffffff", 1, w, kid) + icon(ROLE_ICON[role], x, y, r * 1.15, color, 1.9)
    if style == "initials":
        t = INITIALS[role]
        fs = {1: r * 1.0, 2: r * .62, 3: r * .5}.get(len(t), r * .5)
        if kid:
            body = _ring(x, y, r, color, color, .16, w, kid)
            tc = color
        else:
            body = (f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}"/>'
                    f'<circle cx="{x}" cy="{y}" r="{r - 3}" fill="none" stroke="#fff" stroke-opacity=".35" stroke-width="1.2"/>')
            tc = "#fff"
        return body + (f'<text x="{x}" y="{y + fs * .36:.1f}" text-anchor="middle" font-size="{fs:.1f}" '
                       f'font-weight="800" fill="{tc}" letter-spacing="-.5">{t}</text>')
    if style == "avatar":
        clip = f'<clipPath id="c-{uid}"><circle cx="{x}" cy="{y}" r="{r - (1 if kid else 0)}"/></clipPath>'
        bg = color if not kid else "#ffffff"
        body = [clip, f'<circle cx="{x}" cy="{y}" r="{r}" fill="{bg}"/>']
        if role in PEOPLE:
            fg = "#ffffff" if not kid else color
            op = ".95" if not kid else ".85"
            figs = [(x - r * .32, .72), (x + r * .32, .72)] if role == "반 친구들" else [(x, 1.0)]
            sil = []
            for fx, k in figs:
                hr = r * .3 * k
                hy = y - r * .18
                sil.append(f'<circle cx="{fx:.1f}" cy="{hy:.1f}" r="{hr:.1f}"/>'
                           f'<ellipse cx="{fx:.1f}" cy="{y + r * .78:.1f}" rx="{r * .58 * k:.1f}" ry="{r * .5:.1f}"/>')
            body.append(f'<g clip-path="url(#c-{uid})" fill="{fg}" fill-opacity="{op}">{"".join(sil)}</g>')
            # 역할 표시 배지 (오른쪽 아래)
            bx, by, br = x + r * .7, y + r * .7, r * .42
            body.append(f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="{br:.1f}" fill="#fff" stroke="{color}" stroke-width="1.6"/>'
                        + icon(ROLE_ICON[role], bx, by, br * 1.35, color, 2.4))
        else:
            body.append(icon(ROLE_ICON[role], x, y, r * 1.1, "#ffffff" if not kid else color, 2.0))
        if kid:
            body.append(_ring(x, y, r, color, "none", 0, w, kid))
        return "".join(body)
    if style == "illust":
        clip = f'<clipPath id="c-{uid}"><circle cx="{x}" cy="{y}" r="{r - 1}"/></clipPath>'
        o = [clip, f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}" fill-opacity=".18"/>']
        if role in CHAR:
            hair, hc, shirt, mood, acc = CHAR[role]
            o.append(f'<g clip-path="url(#c-{uid})">{_face(x, y - r * .12, r * .42, hair, hc, shirt, mood, acc)}</g>')
        elif role == "반 친구들":
            o.append(f'<g clip-path="url(#c-{uid})">'
                     f'{_face(x - r * .38, y + r * .05, r * .3, "long", "#6b4a2b", "#fd79a8", "smile", ())}'
                     f'{_face(x + r * .38, y + r * .05, r * .3, "short", "#2d2d2d", "#74b9ff", "smile", ())}</g>')
        else:
            # 기관: 색 바탕 위 아이콘을 두 톤으로 (그림자 + 흰 선)
            o.append(f'<circle cx="{x}" cy="{y}" r="{r * .72:.1f}" fill="{color}"/>')
            o.append(icon(ROLE_ICON[role], x, y, r * .95, "#ffffff", 2.0))
        o.append(_ring(x, y, r, color, "none", 0, w, kid))
        return "".join(o)
    raise ValueError(style)
