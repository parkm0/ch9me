"""ch9.me visual system with locally bundled moodboards and fitting photos."""
import base64
import html
from functools import lru_cache
from pathlib import Path

from recommender import CHARACTERS, CODES
from personal_color import TONES, valid_tone

ASSETS = Path(__file__).parent / 'assets'
LOOK_BOARDS = {
    'BE': 'modern-feminine-board-square',
    'NE': 'sporty-active-board-square',
    'SC': 'soft-preppy-board-square',
    'SE': 'romantic-dreamy-redesign-v5',
    'BC': 'vintage-mix-socks',
}
UPDATED_QUIZ_CARDS = {'Q2': (0, (0, 1, 2)), 'Q4': (1, (1,)), 'Q6': (2, (2,))}
INDIVIDUAL_QUIZ_CARDS = {('Q3', 0): 'flowy', ('Q5', 1): 'trainers'}
SCREEN_REFERENCES = {
    'SR': ('비긴 어게인', '그레타', '여유 있는 핏과 편안한 레이어드'),
    'NR': ('프렌즈', '레이첼 그린', '기본 옷을 간결한 선과 비율로 정리하는 룩'),
    'NC': ('눈물의 여왕', '홍해인', '어깨선과 비율이 정돈된 재킷 스타일링'),
    'SC': ('길모어 걸스', '로리 길모어', '칼라와 니트로 일상에 입는 프레피'),
    'SE': ('라라랜드', '미아', '움직임에 따라 가볍게 흐르는 실루엣'),
    'BE': ('김비서가 왜 그럴까', '김미소', '허리선을 살려 부드럽게 정돈한 오피스 룩'),
    'BR': ('이태원 클라쓰', '조이서', '과감한 비율과 존재감 있는 포인트'),
    'NE': ('스물다섯 스물하나', '나희도', '스포츠에서 가져온 경쾌한 레이어드'),
    'BC': ('500일의 썸머', '썸머', '레트로한 색과 패턴을 섞은 스타일링'),
}

@lru_cache(maxsize=96)
def image_uri(code):
    path = ASSETS / f'{code}.webp'
    if not path.exists():
        return ''
    return 'data:image/webp;base64,' + base64.b64encode(path.read_bytes()).decode()

def scrapbook_css():
    """Masking-tape images for all nine types, as CSS variables (small webp files)."""
    tapes = ''.join(f'--tape-img-{code}:url("{image_uri(f"scrapbook/tape-{code}")}");' for code in CODES)
    return f'<style>:root{{{tapes}}}</style>'

def paper_vars(code):
    """Torn wallpaper for one type: the full frame and its bottom-right piece."""
    return (f'--paper:url(&quot;{image_uri(f"scrapbook/paper-{code}")}&quot;);'
            f'--paper-br:url(&quot;{image_uri(f"scrapbook/paper-{code}-br")}&quot;);'
            f'--paper-tl:url(&quot;{image_uri(f"scrapbook/paper-{code}-tl")}&quot;)')

def board_image(code, cls='board-image'):
    c = CHARACTERS[code]
    asset = LOOK_BOARDS.get(code, code)
    return f'<img class="{cls}" src="{image_uri(asset)}" alt="{html.escape(c["name"])} 의류와 소품 무드보드">'

def fitting_image(code):
    uri = image_uri(f'fittings/{code.lower()}')
    if not uri:
        return ''
    name = html.escape(CHARACTERS[code]['name'])
    return f'<img class="fitting-image" src="{uri}" alt="{name} 코디를 입은 ch9.me 가상 모델의 전신 착용샷" width="800" height="1200">'

def archive_card(code, index=0):
    c = CHARACTERS[code]
    return f'''<article class="archive-card tilt-{index % 3}"><span class="washi tape-{code}" aria-hidden="true"></span>{board_image(code)}
<div class="archive-meta"><span>CH. {c['no']:02d} / {code}</span><span>{c['tag']}</span></div>
<h3>{c['en']}</h3><p>{c['name']}</p></article>'''

def home_mood_collage():
    cards = ''.join(
        f'<div class="home-mood-print tape-{code}"><div class="home-mood-photo">{board_image(code)}'
        f'<span class="home-mood-name" lang="en">{html.escape(CHARACTERS[code]["en"])}</span>'
        '</div></div>' for code in CODES
    )
    return f'''<div class="home-mood-sheet">
<div class="home-mood-caption">THE MOOD ARCHIVE <span>9가지 스타일</span></div>
<div class="home-mood-collage">{cards}</div></div>'''

def home_result_preview():
    looks = ''.join(
        f'<div class="home-preview-look">{fitting_image(code)}'
        f'<span>{CHARACTERS[code]["name"]}</span></div>'
        for code in ('SR', 'BR')
    )
    return f'''<section class="home-result-preview" aria-labelledby="home-result-title">
<div class="home-result-copy">
  <p class="eyebrow">테스트를 끝내면</p>
  <h2 id="home-result-title">내 추구미, 어떤 모습일까?</h2>
  <div class="home-result-list">
    <article><h3>지금 끌리는 두 가지 무드</h3><p>9가지 중 나와 가장 가까운 유형 1·2위를 보여줘요.</p></article>
    <article><h3>착용샷과 옷장에 적용하는 팁</h3><p>AI 착용샷으로 분위기를 보고 내 옷장에 바로 써볼 팁도 받아요.</p></article>
    <article><h3>영화·드라마 속 스타일</h3><p>내 유형과 닮은 영화·드라마 속 인물과 어떤 디테일이 닮았는지 알려줘요.</p></article>
    <article><h3>내게 맞는 상품과 브랜드</h3><p>계절과 예산에 맞는 코디를 보고, 실제 상품과 판매처까지 찾아봐요.</p></article>
  </div>
</div>
<figure class="home-preview-looks"><div>{looks}</div><figcaption>결과 미리보기 · AI 스타일링 예시</figcaption></figure>
</section>'''

def question_card(qid, index, label, tag, chosen=False, tone='unknown', image=None):
    ring = 'outline:2px solid #24241f;' if chosen else ''
    tone = valid_tone(tone)
    individual = INDIVIDUAL_QUIZ_CARDS.get((qid, index))
    updated_row, updated_options = UPDATED_QUIZ_CARDS.get(qid, (0, ()))
    if image:
        asset = image
        background_size, row_position = '100% 100%', 0
    elif individual:
        asset = f'tones/{tone}-{individual}'
        background_size, row_position = '100% 100%', 0
    elif index in updated_options:
        asset = f'tones/{tone}-trend-cards'
        background_size, row_position = '300% 300%', updated_row*50
    elif qid == 'Q4':
        asset = f'tones/{tone}-outerwear'
        background_size, row_position = '300% 100%', 0
    else:
        asset = f'tones/{tone}-questions'
        background_size, row_position = '300% 600%', (int(qid[1:])-1)*20
    return f'''<article class="photo-option" style="{ring}"><div class="question-photo" role="img" aria-label="{html.escape(label)} / {TONES[tone]['label']}" style="background-image:url('{image_uri(asset)}');background-size:{background_size};background-position:{index*50}% {row_position}%;aspect-ratio:2/3"></div>
<div class="photo-caption"><span class="eyebrow">OPTION {index+1:02d}</span><h3>{html.escape(tag)}</h3><p>{html.escape(label)}</p></div></article>'''

def section(en, ko, note=''):
    return f'<div class="section-heading"><div><span class="eyebrow">{ko}</span><h2>{en}</h2></div><p>{note}</p></div>'

def hero():
    return f'''<section class="cover"><div class="cover-copy">
<div class="issue-line">A PERSONAL STYLE ARCHIVE <span>VOL. 01 — 2026 F/W</span></div>
<h1>Find your<br><em>next self.</em></h1>
<p class="cover-ko">이번 시즌, 내가 되고 싶은 나.</p>
<p class="cover-desc">조금은 단정하게, 가끔은 과감하게.<br>끌리는 옷을 하나씩 고르면 내 추구미를 찾아줘요.</p>
<div class="cover-note">9 characters. Endless possibilities.</div></div>
<div class="cover-collage"><div class="cover-board board-back">{board_image('BR')}<span>NO. 07 — STREET EDGE</span></div>
<div class="cover-board board-middle">{board_image('SC')}<span>NO. 04 — SOFT PREPPY</span></div>
<div class="cover-board board-front">{board_image('SE')}<span>NO. 05 — ROMANTIC DREAMY</span></div>
<span class="cover-stamp">a little bit<br>of everything.</span><span class="cover-label">collected, not defined.</span></div></section>'''

