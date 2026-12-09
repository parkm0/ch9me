"""실제 수집 상품 범위와 설명 가능한 편집 추천. 사실값은 수집 시점 기준."""
from itertools import product as combinations
from math import log1p
from html import escape
import re
from recommender import CHARACTERS, score_product
from studio import image_uri
from real_catalog import BRANDS

STYLE_FIRST_LOOKS = frozenset({'BE', 'NE'})

def outfit_reason(p, code):
    """Describe cues visible in the collected product name."""
    cues = {
        'BE': (('스퀘어 넥', '스퀘어 네크라인이 상체의 선을 또렷하게 잡아줘요.'),
               ('drape', '드레이프가 원단에 부드러운 흐름을 더해요.'),
               ('off-shoulder', '오프숄더 네크라인이 어깨선을 강조해요.')),
        'NE': (('윈드브레이커', '윈드브레이커를 가벼운 스포츠 레이어로 골랐어요.'),
               ('트랙', '트랙 디테일이 코디에 스포츠 무드를 더해요.'),
               ('스웨트 팬츠', '편한 스웨트 팬츠를 애슬레저 코디의 하의로 골랐어요.'),
               ('퍼플리스 집업', '집업 플리스를 아우터로 겹쳐 입기 좋아요.')),
    }
    name = p['name'].lower()
    for token, reason in cues.get(code, ()):
        if token in name:
            return reason
    if p['main_code'] == code:
        return '이 스타일의 대표 태그가 붙은 아이템이에요.'
    return '이 무드에 함께 매치할 수 있는 보조 스타일 아이템이에요.'

def scoped_catalog(frame, mode, brand, participants):
    allowed = [brand] if mode == 'storefront' else participants
    return frame[frame['brand_id'].isin(allowed)].copy()

def available(records, budget=10**9):
    return [p for p in records if (not p.get('sold_out',False) if p.get('is_real') else int(p.get('stock',0))>0) and int(p['price'])<=budget]

def distinct_products(records):
    seen=set()
    result=[]
    for p in records:
        key=(p['brand_id'],p.get('family_key',p['product_id']))
        if key not in seen:
            seen.add(key)
            result.append(p)
    return result

def scored(records, code, sub=None, situation=None, budget=10**9, color=None, fit=None):
    rows=[]
    pool=available(records,budget)
    # The style edit must remain recognizable; do not fill it with unrelated neighboring styles.
    pool=[p for p in pool if p['main_code']==code or p.get('sub_code')==code]
    for p in pool:
        score,reasons=score_product(p,code,sub,situation,budget,color,fit)
        if score<3 and p.get('sub_code')!=code:
            continue
        rows.append(dict(product=p,score=score,reasons=reasons))
    return sorted(rows,key=lambda r:(-(r['product'].get('review_count') or 0),-r['score'],r['product']['price'],r['product']['product_id']))

def build_outfit(records, code, sub=None, situation=None, budget=10**9, color=None, fit=None, mixed=False):
    """Compare valid outfit structures; mixed mode rewards different brands without changing diagnosis."""
    ranked=[r for r in scored(records,code,sub,situation,budget,color,fit) if r['product'].get('outfit_eligible',True)]
    style_first = code in STYLE_FIRST_LOOKS
    if style_first:
        ranked.sort(key=lambda r: -r['score'])
    def group(categories):
        return [r for r in ranked if r['product']['category'] in categories][:12]
    shoes=group(['신발'])
    structures=[(group(['상의']),group(['하의'])),(group(['원피스']),)]
    if shoes:
        structures=[groups+(shoes,) for groups in structures]
    best=None
    for groups in structures:
        if not all(groups):
            continue
        for combo in combinations(*groups):
            ids=[r['product']['product_id'] for r in combo]
            if len(ids)!=len(set(ids)):
                continue
            diversity=len({r['product']['brand_id'] for r in combo})
            # Normalize by outfit size so a two-piece dress outfit can compete with separates.
            value=sum(r['score'] for r in combo)/len(combo)+(0.8*(diversity-1) if mixed else 0)
            reviews=sum(log1p(r['product'].get('review_count') or 0) for r in combo)/len(combo)
            priority=(value,reviews) if style_first else (reviews,value)
            tie=(*priority,-sum(r['product']['price'] for r in combo))
            if best is None or tie>best[0]:
                best=(tie,list(combo))
    if best is None:
        tops=group(['상의']) or group(['하의'])
        outers=group(['아우터'])
        if not tops or not outers:
            return []
        best=((0,0),[tops[0]])
    picks=best[1]
    outer=group(['아우터'])
    if outer and (outer[0]['score']>=4 or len(picks)==1):
        picks.append(outer[0])
    # Add one useful accessory, favoring an unrepresented participating brand in platform mode.
    bags=group(['잡화'])
    if bags:
        represented={r['product']['brand_id'] for r in picks}
        bags.sort(key=lambda r: (-(r['product'].get('review_count') or 0),-(r['score']+(0.8 if mixed and r['product']['brand_id'] not in represented else 0)),r['product']['price']))
        picks.append(bags[0])
    return picks

def brand_recommendations(records,code,budget=10**9):
    result=[]
    for brand_id,brand in BRANDS.items():
        catalog=distinct_products([p for p in available(records) if p['brand_id']==brand_id])
        if not catalog:
            continue
        matches=[p for p in catalog if p['main_code']==code or str(p.get('sub_code',''))==code]
        if not matches:
            continue
        affordable=[p for p in matches if int(p['price'])<=budget]
        # Match density, useful categories, and affordable coverage; raw catalog size is not a bonus.
        density=len(matches)/len(catalog)
        coverage=len({p['category'] for p in affordable})/5
        within=len(affordable)/max(len(matches),1)
        score=0.55*density+0.25*coverage+0.20*within
        candidates=sorted(affordable,key=lambda p: (
            p['main_code'] != code, -(p.get('review_count') or 0), p['price'], p['product_id']))
        examples=candidates[:1]
        if len(candidates)>1:
            examples.append(next((p for p in candidates[1:] if p['category'] != candidates[0]['category']), candidates[1]))
        result.append(dict(brand_id=brand_id,brand=brand,score=score,matches=len(matches),
                           affordable=len(affordable),categories=len({p['category'] for p in affordable}),examples=examples))
    return sorted(result,key=lambda x:(-x['score'],x['brand_id']))

def question_products(records,qid,value):
    """해당 선택지가 지지하는 스타일의 명시적 상품만 반환하는 호환 함수."""
    from recommender import QUESTIONS
    q=next((q for q in QUESTIONS if q["id"]==qid),None)
    if q is None:return []
    o=next((o for o in q["options"] if o["value"]==value),None)
    if o is None:return []
    targets=set(o["scores"])
    pool=[p for p in available(records) if p["main_code"] in targets or p.get("sub_code") in targets]
    pool.sort(key=lambda p:(-(p.get("review_count") or 0),p["price"],p["product_id"]))
    return pool[:1]

def product_photo(p,cls='catalog-photo'):
    url=p.get('image_url')
    if isinstance(url,str) and url.startswith(('https://','http://')):
        return f'<img class="{cls}" src="{escape(url,quote=True)}" alt="{escape(p["name"])}" style="object-fit:contain;display:block">'
    try:
        idx=int(p.get('image_index',-1))
    except (ValueError,TypeError):
        idx=-1
    if 0<=idx<25:
        return f'<div class="{cls}" role="img" aria-label="{escape(p["name"])} 가상 상품 이미지" style="background-image:url(\'{image_uri("commerce-products")}\');background-size:500% 500%;background-position:{idx%5*25}% {idx//5*25}%"></div>'
    from moodboard import sticker,product_kind,GROUP_HEX
    return f'<div class="{cls}">{sticker(product_kind(p["name"]),GROUP_HEX.get(p["color"],"#D8C8B0"),size=150)}</div>'

def product_card(p,reason=''):
    fit=' · '+escape(p['fit']) if p['fit']!='미확인' else ''
    rank=' · '+escape(p.get('source_platform',''))
    if p.get('source_rank'):
        rank+=f' · 브랜드 판매순 {int(p["source_rank"])}위'
    status='<p style="color:#a33f39">수집 당시 품절 표시</p>' if p.get('sold_out') else ''
    reviews='<p class="review-evidence">후기 '+escape(str(p['review_display']))+' · '+escape(p['checked_date'])+' 확인</p>' if p.get('review_count') else ''
    return f'<article class="catalog-card">{product_photo(p)}<div class="catalog-copy"><span class="eyebrow">{escape(p["brand_name"])}{rank}</span><h3>{escape(p["name"])}</h3><strong>₩{int(p["price"]):,}</strong>{status}{reviews}<p>{escape(str(p.get("color_name",p["color"])))}{fit}</p><p class="product-reason">{escape(reason)}</p></div></article>'

BRAND_FEATURES = (
    (r'lace|레이스', '레이스 디테일'), (r'frill|프릴|ruffle', '프릴 디테일'),
    (r'bow|ribbon|리본', '리본 디테일'), (r'drap|드레이프', '흐르는 드레이프'),
    (r'corduroy|코듀로이', '코듀로이 소재'), (r'mohair|모헤어', '모헤어 질감'),
    (r'check|체크|gingham', '체크 패턴'), (r'flor|flower|플라워', '꽃 모티프'),
    (r'pleat|플리츠', '플리츠 주름'), (r'sheer|시어', '가벼운 시어 소재'),
    (r'blazer|블레이저', '정돈된 재킷 실루엣'), (r'cargo|카고', '카고 포켓'),
    (r'track|트랙', '스포티한 트랙 디자인'), (r'wind\s*break|윈드브레이커|바람막이', '가벼운 윈드브레이커'),
    (r'wide|와이드', '여유 있는 와이드 핏'), (r'crop|크롭', '짧게 떨어지는 크롭 기장'),
    (r'knit|니트', '니트 질감'), (r'loafer|로퍼', '단정한 로퍼 라인'),
    (r'mary\s*jane|메리\s*제인', '메리제인 스트랩'), (r'fur|양털', '퍼 디테일'),
)


def brand_card(item, code, rank=None):
    brand = item['brand']
    picks = []
    for product in item['examples']:
        name = product['name']
        feature = next((cue for pattern, cue in BRAND_FEATURES if re.search(pattern, name, re.I)), '')
        category = '소품' if product['category'] == '잡화' else product['category']
        detail = ' · '.join(part for part in (category, feature) if part)
        picks.append(f'<li>{product_photo(product, "brand-match-photo")}'
                     f'<div><span>{escape(detail)}</span><strong>{escape(name)}</strong></div></li>')
    rank_label = f'<span class="brand-rank">{rank}.</span> ' if rank is not None else ''
    return (f'<article class="brand-card" style="border-top:3px solid {brand["color"]}">'
            f'<h3>{rank_label}{escape(brand["name"])}</h3>'
            f'<p class="brand-match-label">{escape(CHARACTERS[code]["name"])}에 어울리는 아이템</p>'
            f'<ul class="brand-match-list">{"".join(picks)}</ul>'
            f'<p class="brand-evidence">이 계절에 맞는 연결 상품 {item["affordable"]}개</p></article>')
