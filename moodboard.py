"""무드보드 감성 그래픽: 오려 붙인 스티커 옷 일러스트, 마스킹테이프, 종이 카드 (전부 직접 그린 SVG/CSS)"""
from __future__ import annotations

import base64
import itertools

_uid = itertools.count()

# 종이 위에 오려 붙인 느낌을 내는 전역 스타일
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=Gowun+Batang:wght@400;700&family=Nanum+Pen+Script&family=Noto+Sans+KR:wght@400;500;700&family=Special+Elite&display=swap');
html, body, [class*="css"], .stMarkdown { font-family: 'Noto Sans KR', sans-serif; }
[data-testid="stAppViewContainer"] {
  background-color: #F3EEE6;
  background-image:
    radial-gradient(rgba(120,100,80,.06) 1px, transparent 1px),
    radial-gradient(rgba(120,100,80,.05) 1px, transparent 1px);
  background-size: 7px 7px, 13px 13px; background-position: 0 0, 3px 5px;
}
[data-testid="stHeader"] { background: transparent; }
[class^='mb-'], [class*=' mb-'] { word-break: keep-all; }
.mb-en { font-family: 'DM Serif Display', serif; letter-spacing: .5px; }
.mb-type { font-family: 'Special Elite', monospace; letter-spacing: 1.5px; text-transform: uppercase; }
.mb-hand { font-family: 'Nanum Pen Script', cursive; }
.mb-q { font-family: 'Gowun Batang', serif; font-weight: 700; font-size: 34px; line-height: 1.3; color: #1d1b19; margin: 4px 0 2px; }
.mb-progress { display:flex; gap:6px; margin: 6px 0 14px; }
.mb-progress span { flex:1; height:6px; background: rgba(0,0,0,.08); border-radius: 3px; }
.mb-progress span.on { background: #1d1b19; }
.mb-card { position: relative; background: #FFFDF8; padding: 18px 14px 12px; margin: 14px 6px 6px;
  box-shadow: 0 1px 0 rgba(0,0,0,.04), 0 10px 22px rgba(60,40,20,.13); height: 292px; box-sizing: border-box; }
.mb-card.kraft { background: #E8D9BF; }
.mb-card.grid { background-color:#FFFDF8; background-image: linear-gradient(rgba(80,120,160,.10) 1px, transparent 1px),
  linear-gradient(90deg, rgba(80,120,160,.10) 1px, transparent 1px); background-size: 16px 16px; }
.mb-tape { position:absolute; width: 78px; height: 22px; top: -11px; left: 50%; margin-left:-39px;
  background: rgba(236, 222, 170, .78); box-shadow: 0 1px 2px rgba(0,0,0,.08);
  clip-path: polygon(3% 0, 97% 4%, 100% 50%, 96% 100%, 2% 96%, 0 50%); }
.mb-tape.pink { background: rgba(242, 190, 200, .8); } .mb-tape.sage { background: rgba(190, 210, 180, .8); }
.mb-tape.blue { background: rgba(176, 200, 226, .8); }
.mb-stickers { position: relative; height: 165px; }
.mb-stickers img { position: absolute; filter: drop-shadow(0 5px 6px rgba(40,30,20,.22)); }
.mb-label { display:inline-block; background:#fff; padding: 3px 10px 4px; font-family: 'Nanum Pen Script', cursive;
  font-size: 23px; line-height: 1.1; color:#1d1b19; box-shadow: 0 2px 5px rgba(0,0,0,.12); }
.mb-tag { font-family: 'DM Serif Display', serif; font-style: italic; font-size: 15px; color: #6b5d4f; margin-top: 6px; }
.mb-chip { display:inline-block; background:#fff; width: 92px; padding: 0 0 8px; margin: 0 4px;
  box-shadow: 0 6px 14px rgba(60,40,20,.15); font-family: 'Special Elite', monospace; font-size: 10px; color:#333; }
.mb-chip div { height: 70px; margin-bottom: 6px; }
.mb-polaroid { background:#fff; padding: 10px 10px 12px; box-shadow: 0 10px 20px rgba(60,40,20,.15); margin: 10px 4px; }
.mb-polaroid .ph { height: 150px; display:flex; align-items:center; justify-content:center; background:#F1ECE3; }
.mb-polaroid .nm { font-family: 'Nanum Pen Script', cursive; font-size: 22px; line-height: 1.1; margin-top: 8px; color:#1d1b19; }
.mb-polaroid .meta { font-size: 12px; color:#6b6158; margin-top: 4px; line-height: 1.5; }
.mb-note { background: #FFFDF8; padding: 14px 16px; box-shadow: 0 6px 14px rgba(60,40,20,.12);
  background-image: repeating-linear-gradient(transparent, transparent 27px, rgba(120,150,190,.25) 28px); line-height: 28px; }
div[data-testid="stButton"] > button { border-radius: 2px; border: 1.5px dashed #1d1b19; background: rgba(255,255,255,.7);
  font-family: 'Nanum Pen Script', cursive; font-size: 22px; color: #1d1b19; padding: 2px 10px; }
div[data-testid="stButton"] > button p { font-family: 'Nanum Pen Script', cursive; font-size: 24px; }
.mb-polaroid .ph img { filter: drop-shadow(0 5px 6px rgba(40,30,20,.22)); }
div[data-testid="stButton"] > button:hover { background: #1d1b19; color: #fff; border-color: #1d1b19; }
div[data-testid="stButton"] > button[kind="primary"] { background:#1d1b19; color:#fff; border-style: solid; }
</style>
"""

ROT = [-3.5, 2.5, -1.5, 3, -2.5, 1.5, -1, 2, -3]
TAPES = ["", "pink", "sage", "blue"]
PAPERS = ["", "kraft", "grid", "", "grid", "kraft", "", "kraft", "grid"]


def _dark(hex_color: str) -> bool:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return (r * 299 + g * 587 + b * 114) / 1000 < 110


# 옷 실루엣 (viewBox 0 0 100 100)
SHAPES = {
    "knit": "M30 20 L44 14 Q50 22 56 14 L70 20 L88 44 L77 52 L70 44 L70 86 L30 86 L30 44 L23 52 L12 44 Z",
    "blouse": "M32 22 L45 16 Q50 24 55 16 L68 22 Q86 26 86 44 L76 50 L68 42 L69 84 L31 84 L32 42 L24 50 L14 44 Q14 26 32 22 Z",
    "shirt": "M30 20 L43 14 L50 26 L57 14 L70 20 L88 46 L78 52 L70 42 L70 88 L30 88 L30 42 L22 52 L12 46 Z",
    "tee": "M30 22 L44 17 Q50 25 56 17 L70 22 L85 34 L75 44 L70 39 L70 82 L30 82 L30 39 L25 44 L15 34 Z",
    "crop": "M32 30 L44 25 Q50 32 56 25 L68 30 L83 42 L74 50 L68 45 L68 66 L32 66 L32 45 L26 50 L17 42 Z",
    "jacket": "M29 18 L42 13 L50 40 L58 13 L71 18 L88 46 L78 52 L71 43 L71 88 L29 88 L29 43 L22 52 L12 46 Z",
    "coat": "M33 10 L44 7 L50 32 L56 7 L67 10 L84 40 L76 46 L70 38 L74 96 L26 96 L30 38 L24 46 L16 40 Z",
    "hoodie": "M36 22 Q36 8 50 8 Q64 8 64 22 L72 24 L88 48 L78 54 L71 46 L71 88 L29 88 L29 46 L22 54 L12 48 L28 24 Z",
    "skirt": "M35 22 L65 22 L80 84 L20 84 Z",
    "miniskirt": "M33 34 L67 34 L76 66 L24 66 Z",
    "flare": "M38 22 L62 22 Q80 60 84 82 Q50 90 16 82 Q20 60 38 22 Z",
    "wide": "M32 12 L68 12 L80 92 L56 92 L50 40 L44 92 L20 92 Z",
    "straight": "M34 12 L66 12 L68 92 L53 92 L50 40 L47 92 L32 92 Z",
    "slacks": "M34 12 L66 12 L70 92 L54 92 L50 38 L46 92 L30 92 Z",
    "cargo": "M31 12 L69 12 L77 92 L56 92 L50 40 L44 92 L23 92 Z",
    "dress": "M40 10 L60 10 L61 34 L82 90 Q50 96 18 90 L39 34 Z",
    "loafer": "M10 62 Q12 48 30 50 L62 52 Q86 54 90 68 L90 74 L10 74 Z",
    "flat": "M12 64 Q14 52 32 54 L64 55 Q86 57 88 68 L88 72 L12 72 Z",
    "sneaker": "M10 58 Q12 44 28 46 L48 50 Q74 52 86 62 L90 74 L10 74 Z",
    "boot": "M30 12 L56 12 L57 56 Q84 58 88 74 L88 84 L30 84 Z",
    "heel": "M12 66 Q30 46 60 56 L90 64 L88 70 L64 66 L60 84 L56 84 L56 66 L14 70 Z",
    "shoulderbag": "M18 42 L82 42 L78 84 L22 84 Z",
    "tote": "M20 36 L80 36 L76 90 L24 90 Z",
    "crossbody": "M30 58 L70 58 L70 86 L30 86 Z",
    "earring": "",
}
DETAILS = {
    "knit": "<path d='M34 82 L66 82 M34 78 L66 78' stroke='{d}' stroke-width='1.2' opacity='.5'/>",
    "shirt": "<path d='M50 26 L50 88' stroke='{d}' stroke-width='1' opacity='.5'/><circle cx='50' cy='40' r='1.3' fill='{d}'/><circle cx='50' cy='55' r='1.3' fill='{d}'/><circle cx='50' cy='70' r='1.3' fill='{d}'/>",
    "jacket": "<path d='M50 40 L50 88 M42 13 L46 40 M58 13 L54 40' stroke='{d}' stroke-width='1.1' opacity='.55' fill='none'/>",
    "coat": "<path d='M28 60 L72 60' stroke='{d}' stroke-width='3' opacity='.35'/><path d='M50 32 L50 96' stroke='{d}' stroke-width='1' opacity='.5'/>",
    "hoodie": "<path d='M42 20 Q50 30 58 20' stroke='{d}' stroke-width='1.2' fill='none' opacity='.6'/><rect x='38' y='62' width='24' height='12' fill='none' stroke='{d}' stroke-width='1' opacity='.5'/>",
    "skirt": "<path d='M42 22 L36 84 M50 22 L50 84 M58 22 L64 84' stroke='{d}' stroke-width='1' opacity='.4'/>",
    "cargo": "<rect x='24' y='52' width='14' height='14' fill='none' stroke='{d}' stroke-width='1' opacity='.6'/><rect x='62' y='52' width='14' height='14' fill='none' stroke='{d}' stroke-width='1' opacity='.6'/>",
    "dress": "<path d='M42 10 L42 4 M58 10 L58 4' stroke='{d}' stroke-width='1.5'/>",
    "loafer": "<path d='M40 54 L62 56' stroke='{d}' stroke-width='2' opacity='.6'/>",
    "flat": "<path d='M40 56 Q48 50 56 56' stroke='{d}' stroke-width='1.5' fill='none' opacity='.7'/>",
    "sneaker": "<path d='M10 68 L90 68' stroke='#d8d2c8' stroke-width='5'/><path d='M36 50 L44 56 M42 50 L50 57 M48 51 L56 58' stroke='{d}' stroke-width='1.3' opacity='.6'/>",
    "boot": "<path d='M30 78 L88 78' stroke='{d}' stroke-width='4' opacity='.35'/>",
    "shoulderbag": "<path d='M30 42 Q50 10 70 42' stroke='{c}' stroke-width='4' fill='none'/><rect x='46' y='52' width='8' height='5' fill='{d}' opacity='.5'/>",
    "tote": "<path d='M36 36 Q36 14 46 14 Q50 14 50 36 M54 36 Q54 14 60 14 Q66 14 64 36' stroke='{c}' stroke-width='3.5' fill='none'/>",
    "crossbody": "<path d='M30 60 L20 10 M70 60 L80 10' stroke='{c}' stroke-width='2.5' fill='none'/><path d='M30 68 L70 68' stroke='{d}' stroke-width='1' opacity='.5'/>",
}


def _pattern(pid: str, kind: str, color: str) -> str:
    line = "#1d1b19" if not _dark(color) else "#FFFFFF"
    if kind == "stripe":
        return f"<pattern id='{pid}' width='8' height='8' patternUnits='userSpaceOnUse'><rect width='8' height='8' fill='{color}'/><rect width='8' height='3' fill='{line}' opacity='.35'/></pattern>"
    if kind == "check":
        return (f"<pattern id='{pid}' width='12' height='12' patternUnits='userSpaceOnUse'><rect width='12' height='12' fill='{color}'/>"
                f"<rect width='12' height='3' fill='{line}' opacity='.25'/><rect width='3' height='12' fill='{line}' opacity='.25'/></pattern>")
    if kind == "floral":
        return (f"<pattern id='{pid}' width='14' height='14' patternUnits='userSpaceOnUse'><rect width='14' height='14' fill='{color}'/>"
                f"<circle cx='4' cy='4' r='2.2' fill='#fff' opacity='.85'/><circle cx='11' cy='10' r='2' fill='#7A1F1F' opacity='.6'/></pattern>")
    if kind == "knit":
        return (f"<pattern id='{pid}' width='6' height='6' patternUnits='userSpaceOnUse'><rect width='6' height='6' fill='{color}'/>"
                f"<path d='M0 0 L3 6 L6 0' stroke='{line}' stroke-width='.6' fill='none' opacity='.25'/></pattern>")
    if kind == "shine":
        return (f"<linearGradient id='{pid}' x1='0' y1='0' x2='1' y2='1'><stop offset='0' stop-color='{color}'/>"
                f"<stop offset='.45' stop-color='#ffffff' stop-opacity='.55'/><stop offset='.55' stop-color='{color}'/><stop offset='1' stop-color='{color}'/></linearGradient>")
    return ""


def _img(body: str, size: int, style: str) -> str:
    """SVG를 <img> 데이터 URI로 감싼다 (Streamlit의 HTML 정리기가 인라인 SVG를 지우기 때문)."""
    svg = f"<svg xmlns='http://www.w3.org/2000/svg' width='{size}' height='{size}' viewBox='0 0 100 100'>{body}</svg>"
    uri = "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode()
    return f"<img src='{uri}' width='{size}' height='{size}' style='{style}' alt=''>"


def sticker(kind: str, color: str, pattern: str = "", size: int = 120, x: int = 0, y: int = 0, rot: float = 0) -> str:
    """오려 붙인 스티커 한 장 (흰 테두리 + 그림자)."""
    pid = f"p{next(_uid)}"
    d = "#1d1b19" if not _dark(color) else "#F3EEE6"
    style = f"left:{x}px;top:{y}px;transform:rotate({rot}deg)"
    if kind == "swatch":
        return (f"<div class='mb-chip' style='position:absolute;{style}'><div style='background:{color}'></div>"
                f"&nbsp;{pattern.upper()}<br>&nbsp;{color.upper()}</div>")
    if kind == "earring":
        body = ("<g stroke='#fff' stroke-width='6'><circle cx='38' cy='40' r='9' fill='#fff'/><circle cx='62' cy='52' r='9' fill='#fff'/></g>"
                f"<circle cx='38' cy='40' r='9' fill='{color}' stroke='#c9c2b5'/><circle cx='62' cy='52' r='9' fill='{color}' stroke='#c9c2b5'/>"
                "<circle cx='35' cy='37' r='2.5' fill='#fff'/><circle cx='59' cy='49' r='2.5' fill='#fff'/>")
        return _img(body, size, style)
    path = SHAPES.get(kind, SHAPES["tee"])
    defs = _pattern(pid, pattern, color)
    fill = f"url(#{pid})" if defs else color
    detail = DETAILS.get(kind, "").format(d=d, c=color)
    body = (f"<defs>{defs}</defs><path d='{path}' fill='#fff' stroke='#fff' stroke-width='9' stroke-linejoin='round'/>"
            f"<path d='{path}' fill='{fill}' stroke='rgba(0,0,0,.25)' stroke-width='.8' stroke-linejoin='round'/>{detail}")
    return _img(body, size, style)


def stickers(visual: list[tuple], width: int = 210, height: int = 165) -> str:
    """스티커 여러 장을 겹쳐 흩뿌린다."""
    n = len(visual)
    out = []
    if visual and visual[0][0] == "swatch":
        for i, (k, c, p) in enumerate(visual):
            out.append(sticker(k, c, p, x=6 + i * 62, y=12 + (i % 2) * 18, rot=ROT[i] * 1.6))
    else:
        size = {1: 150, 2: 120, 3: 100}.get(n, 100)
        spots = {1: [(30, 6)], 2: [(4, 14), (90, 34)], 3: [(0, 4), (78, 30), (44, 70)]}.get(n, [(i * 50, 20) for i in range(n)])
        for i, ((k, c, p), (x, y)) in enumerate(zip(visual, spots)):
            out.append(sticker(k, c, p, size=size, x=x, y=y, rot=ROT[i + 2] * 2.2))
    return f"<div class='mb-stickers' style='height:{height}px;max-width:{width + 40}px;margin:0 auto'>{''.join(out)}</div>"


def card(visual: list[tuple], label: str, tag: str = "", i: int = 0, chosen: bool = False) -> str:
    rot = ROT[i % len(ROT)]
    paper = PAPERS[i % len(PAPERS)]
    tape = TAPES[i % len(TAPES)]
    ring = "outline: 3px solid #1d1b19; outline-offset: 4px;" if chosen else ""
    return (f"<div class='mb-card {paper}' style='transform:rotate({rot}deg);{ring}'><div class='mb-tape {tape}'></div>"
            f"{stickers(visual)}<div style='text-align:center;margin-top:4px'><span class='mb-label' style='transform:rotate({-rot * .6}deg)'>{label}</span>"
            f"<div class='mb-tag'>{tag}</div></div></div>")


# 상품명으로 스티커 종류 고르기 (폴라로이드용)
NAME_KIND = [("카디건", "knit"), ("니트", "knit"), ("블라우스", "blouse"), ("볼레로", "blouse"), ("셔츠", "shirt"),
             ("티", "tee"), ("탑", "crop"), ("후드", "hoodie"), ("트렌치", "coat"), ("코트", "coat"), ("재킷", "jacket"),
             ("셋업", "jacket"), ("베스트", "tee"), ("미니 스커트", "miniskirt"), ("스커트", "skirt"), ("원피스", "dress"),
             ("카고", "cargo"), ("와이드", "wide"), ("트랙", "wide"), ("슬랙스", "slacks"), ("데님", "straight"),
             ("로퍼", "loafer"), ("플랫", "flat"), ("메리제인", "flat"), ("스니커즈", "sneaker"), ("부츠", "boot"),
             ("힐", "heel"), ("토트", "tote"), ("크로스", "crossbody"), ("메신저", "crossbody"), ("숄더백", "shoulderbag"),
             ("이어링", "earring"), ("헤어밴드", "earring"), ("볼캡", "tee")]
GROUP_HEX = {"뉴트럴": "#D8C8B0", "파스텔": "#EBC6D0", "다크": "#2B2B30", "비비드": "#C8343E"}


def product_kind(name: str) -> str:
    for word, kind in NAME_KIND:
        if word in name:
            return kind
    return "tee"


def polaroid(p: dict, i: int, reasons: list[str] | None = None, score: int | None = None) -> str:
    rot = ROT[(i + 3) % len(ROT)]
    kind = product_kind(p["name"])
    hexc = GROUP_HEX.get(p["color"], "#D8C8B0")
    why = (f"<div class='meta'>점수 {score} · {' / '.join(r.split(' +')[0] for r in reasons)}</div>" if reasons else "")
    return (f"<div class='mb-polaroid' style='transform:rotate({rot}deg)'><div class='ph'>{sticker(kind, hexc, '', size=130)}</div>"
            f"<div class='nm'>{p['name']}</div><div class='meta'>₩{int(p['price']):,} · {p['color']} · {p['fit']} · 재고 {int(p['stock'])}</div>{why}</div>")


def progress(step: int, total: int) -> str:
    bars = "".join(f"<span class='{'on' if k <= step else ''}'></span>" for k in range(total))
    return f"<div class='mb-progress'>{bars}</div>"
