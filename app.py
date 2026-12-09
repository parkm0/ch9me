"""ch9.me — a personal style archive. Run: python -m streamlit run app.py"""
from datetime import date
from pathlib import Path
from urllib.parse import urlencode
from uuid import uuid4
import html
import pandas as pd
import streamlit as st
from real_catalog import load_real_products, CATALOG_PATH, STYLE_BRANDS
from operator_access import authorized_scope, operator_configuration, presentation_mode
from operator_insights import available_in_budgets, audience_responses, demo_responses, render_operator_insights
from response_store import AGE_BANDS, append_response, read_responses, result_row, update_result
from result_feedback import render_result_feedback
from recommendation_activity import VISIBILITY_TRACKER, append_activity, read_activity, reaction_event
from test_funnel import BROWSER_ID, valid_browser_id
from traffic_channels import CHANNEL_LABELS, configured_partner_entries, demo_platform_records

from agents import AGENTS, RecommendAgent, ReportAgent, SeasonAgent, TaggingAgent
from moodboard import polaroid, progress
from studio import SCREEN_REFERENCES, archive_card, board_image, fitting_image, home_mood_collage, home_result_preview, paper_vars, scrapbook_css, section, question_card
from personal_color import TONES, valid_tone, palette_html, style_palette_html
from seasonality import current_season, seasonal_products
from commerce import BRANDS, STYLE_FIRST_LOOKS, outfit_reason, scoped_catalog, build_outfit, scored, brand_recommendations, question_products, product_card as commerce_card, product_photo, brand_card, distinct_products
from recommender import (BUDGETS, CHARACTERS, CODES, OUTERWEAR_QUESTION, QUESTIONS, RESULT_HASHTAGS, TAXONOMY_VERSION, DIAGNOSIS_VERSION,
                         WEIGHTS, diagnose, finishing_options, label)

DATA = Path(__file__).parent / 'data'
RESPONSES = DATA / 'responses-v2.csv'
RECOMMENDATION_ACTIVITY = DATA / 'recommendation-activity.jsonl'
TEST_STARTS = DATA / 'test-starts.jsonl'
DATA.mkdir(parents=True,exist_ok=True)
SHOP = 'CH9 SELECT'
PAGES = ['① 추구미 찾기', '② 내 추구미 캐릭터', '③ 쇼핑몰 진단 리포트', '④ 상품 태깅 에이전트', '⑤ 에이전트·모델 설명']
OPERATOR_PAGES = {'insights', *PAGES[2:]}
DEMO_OPERATOR_ROLES = {
    'owner': 'ch9.me 전체 운영자',
    'brand': '브랜드 담당자',
    'platform': '제휴 플랫폼 담당자',
}
DEMO_PLATFORM_BRANDS = ('sculptor', 'grove', 'rolarola')
QUESTION_COUNT = len(QUESTIONS) + 1
st.set_page_config(page_title='ch9.me — Find your next self', page_icon='✳', layout='wide', initial_sidebar_state='collapsed')
st.html('<style>' + (Path(__file__).parent / 'theme.css').read_text(encoding='utf-8') + '</style>')
st.html(scrapbook_css())
presenting = presentation_mode()

def all_products_df():
    return load_real_products()

def products_df():
    return scoped_catalog(all_products_df(),ss.commerce_mode,ss.active_brand,ss.active_participants)

def responses_df():
    return read_responses(RESPONSES)

ss = st.session_state
for key, value in dict(log=[], result=None, tried=[], pending_tag=None, page=PAGES[0], step=-1, ans={}, preview=None, personal_tone='unknown', tone_confirmed=False, resume_step=0,commerce_mode='platform',active_brand='rolarola',active_participants=list(BRANDS),carts={},events=[],brand_view='rolarola').items():
    ss.setdefault(key, value)
ss.setdefault('entry_channel', 'direct')
ss.setdefault('demo_platform_brands', list(DEMO_PLATFORM_BRANDS))
ss.setdefault('demo_operator_role', 'owner')
ss.setdefault('demo_operator_brand', 'sculptor')
if presenting and not ss.get('_presentation_started'):
    ss._presentation_started = True
    # Public demo opens on the customer home; local presentation opens on operator insights.
    ss.page = PAGES[0] if __import__('os').environ.get('CH9_PUBLIC_DEMO') == '1' else 'insights'
if ss.get('_catalog_version') != 'style-edit-2026-12-02':
    ss.active_brand, ss.brand_view = 'rolarola', 'rolarola'
    ss.commerce_mode='platform'
    ss.active_participants = list(BRANDS)
    for key in ['merchant_choice','participant_choice','brand_category','product_id','catalog_category','catalog_style']:
        ss.pop(key,None)
    if ss.page in ['product','brand','bag']:
        ss.page=PAGES[0]
    ss._catalog_version='style-edit-2026-12-02'
if ss.get('_taxonomy_version') != TAXONOMY_VERSION:
    # Do not reinterpret legacy results as the newly defined styles.
    ss.result, ss.ans, ss.tried, ss.preview = None, {}, [], None
    ss.step, ss.resume_step = -1, 0
    for key in ['view_code','film','pending_tag','_recommend_key','response_row','catalog_style']:
        ss.pop(key,None)
    ss.log=[]
    ss._taxonomy_version=TAXONOMY_VERSION
if ss.get('_diagnosis_version') != DIAGNOSIS_VERSION:
    # In-progress answers can refer to cards whose meaning has changed.
    if ss.page == PAGES[0] and ss.step != -1 and ss.ans:
        ss.ans = {}
        ss.resume_step = 0
        ss.step = 0 if ss.tone_confirmed else -2
    ss._diagnosis_version = DIAGNOSIS_VERSION
if ss.page == PAGES[0]:
    ss.step = min(ss.step, QUESTION_COUNT)
    if ss.step == QUESTION_COUNT and 'Q7' not in ss.ans:
        ss.step = QUESTION_COUNT - 1
    ss.resume_step = min(ss.resume_step, QUESTION_COUNT - 1)
if ss.page == PAGES[0] and ss.ans.get('Q4') not in {option['value'] for option in OUTERWEAR_QUESTION['options']}:
    outerwear_step = QUESTIONS.index(OUTERWEAR_QUESTION)
    ss.step = min(ss.step, outerwear_step)
    ss.resume_step = min(ss.resume_step, outerwear_step)
if len(ss.log) > 300:
    ss.log = ss.log[-300:]
if ss.get('_budget_catalog_version') != 1:
    additions=['musinsastandardwoman','spao','luvistrue','AVAN']
    if set(ss.active_participants)==set(BRANDS)-set(additions):
        ss.active_participants=list(BRANDS)
        ss.pop('participant_choice',None)
    ss._budget_catalog_version=1

def navigate(target):
    ss.page = target
    ss.preview = None
    ss.pop('insight_report_scope', None)


def open_insight_report(scope):
    navigate(PAGES[2])
    ss.insight_report_scope = scope


def back_to_insights():
    scope = ss.get('insight_report_scope')
    navigate('insights')
    if scope:
        ss.insight_return_scope = scope

def start():
    ss.page, ss.step, ss.ans, ss.preview, ss.resume_step = PAGES[0], -2, {}, None, 0
    ss.pending_test_start = {
        'response_id': uuid4().hex, 'created': str(date.today()), **commerce_scope(),
    }
    record_test_start()


def start_partner_demo(channel, brand=None):
    if not presenting:
        return
    ss.commerce_mode = ss.entry_channel = ss.demo_channel_choice = channel
    if channel == 'storefront':
        ss.active_brand = ss.merchant_choice = brand
    else:
        ss.active_participants = list(ss.demo_platform_brands)
        ss.participant_choice = list(ss.demo_platform_brands)
    ss.insight_brand, ss.insight_audience, ss.insight_age_band = brand or 'platform_all', channel, '전체'
    ss.pop('insight_return_scope', None)
    navigate(PAGES[0])
    start()


def reset_demo_insight_filters():
    for key in ('insight_brand', 'insight_audience', 'insight_age_band', 'insight_return_scope',
                'insight_report_scope', 'reaction_style'):
        ss.pop(key, None)


def select_demo_role():
    if ss.demo_operator_role != ss.demo_role_picker:
        ss.demo_operator_role = ss.demo_role_picker
        reset_demo_insight_filters()


def select_demo_brand():
    if ss.demo_operator_brand != ss.demo_brand_picker:
        ss.demo_operator_brand = ss.demo_brand_picker
        reset_demo_insight_filters()


def record_test_start():
    attempt = ss.get('pending_test_start')
    browser = ss.get('funnel_browser_id')
    if not attempt or not browser or attempt.get('recorded'):
        return
    row = {**attempt, 'browser_id': browser}
    if presenting:
        ss.setdefault('demo_test_starts', []).append(row)
    elif not append_activity(TEST_STARTS, [row]):
        return
    attempt['recorded'] = True

def change_tone():
    ss.resume_step, ss.step = max(0, ss.step), -2

def explore(code):
    ss.preview, ss.page = code, PAGES[1]

def try_style(code):
    result = ss.result
    if result and code == result['code']:
        navigate(PAGES[1])
        return
    if result and code not in ss.tried:
        ss.tried.append(code)
        if not presenting:
            update_result(RESPONSES, result.get('response_id'), ss.get('response_row'), result['code'],
                          {'tried':','.join(ss.tried)})
    explore(code)

def choose(qid, value):
    ss.ans[qid] = value
    ss.step += 1

def finish_quiz(age_band=None):
    if ss.page != PAGES[0] or ss.step != QUESTION_COUNT or 'Q7' not in ss.ans:
        return
    result = diagnose(ss.ans)
    attempt = ss.get('pending_test_start')
    if attempt:
        ss.setdefault('funnel_browser_id', ss.setdefault('funnel_fallback_id', uuid4().hex))
        record_test_start()
    response_id = attempt['response_id'] if attempt else uuid4().hex
    scope = commerce_scope()
    if attempt:
        scope = {key: attempt.get(key) for key in scope}
    result.update(personal_tone=ss.personal_tone, diagnosis_version=DIAGNOSIS_VERSION,
                  taxonomy_version=TAXONOMY_VERSION, response_id=response_id)
    row = dict(
        response_id=response_id, created=str(date.today()), source='실제', code=result['code'], sub=result['sub'] or '',
        situation='', budget='', tried='', purchased=0, personal_tone=ss.personal_tone,
        diagnosis_version=DIAGNOSIS_VERSION, taxonomy_version=TAXONOMY_VERSION,
        **scope,
        age_band=age_band if age_band in AGE_BANDS else '',
    )
    ss.response_row = None if presenting else append_response(RESPONSES, row)
    if presenting:
        ss.setdefault('demo_reaction_audience', []).append(row)
    ss.pop('pending_test_start', None)
    ss.reaction_context = scope
    ss.reaction_seen = set()
    ss.pop('result_budget', None)
    ss.pop('result_category', None)
    ss.result, ss.tried, ss.view_code = result, [], result['code']
    ss.log.append(dict(time=pd.Timestamp.now().strftime('%H:%M:%S'), agent='진단 엔진', step='계산', detail=' / '.join(result['steps'])))
    ss.step, ss.page, ss.preview = -1, PAGES[1], None

def open_product(pid):
    ss.product_return=ss.page
    ss.product_id,ss.page=pid,'product'
    ss.events.append(dict(event='product_view',product_id=pid,mode=ss.commerce_mode,context=cart_context()))

def open_brand(brand):
    ss.brand_view,ss.page=brand,'brand'


def save_reactions(items, event):
    response_id = ss.result['response_id']
    seen = ss.setdefault('reaction_seen', set())
    pending = {(event, token): reaction_event(response_id, event, item)
               for token, item in items.items() if (event, token) not in seen}
    if not pending:
        return
    if presenting:
        ss.setdefault('demo_reaction_events', []).extend(pending.values())
    elif not append_activity(RECOMMENDATION_ACTIVITY, pending.values()):
        return
    seen.update(pending)


def open_recommendation(kind, item_id, item=None):
    if item:
        save_reactions({f'{kind}-{item_id}': item}, 'click')
    if kind == 'brand':
        open_brand(item_id)
    else:
        open_product(item_id)

def recommendation_heading(number, title, subtitle, note='', anchor=''):
    note_html = f'<p class="recommendation-note">{note}</p>' if note else ''
    anchor_attr = f' id="{anchor}"' if anchor else ''
    return f'''<header class="recommendation-heading"{anchor_attr}>
<div><h2><span>{number:02d}</span>{title}</h2><p lang="en">{subtitle}</p></div>{note_html}
</header>'''

def recommendation_reason(entry):
    return ' / '.join(reason.split(' +', 1)[0] for reason in entry['reasons']
                      if not reason.startswith('상품당 예산'))

def product_grid(records,prefix,columns=4,reason_map=None,reactions=None):
    with st.container(key='grid-'+prefix):
        for offset in range(0,len(records),columns):
            for col,p in zip(st.columns(columns),records[offset:offset+columns]):
                with col:
                    pid = p['product_id']
                    card = commerce_card(p,(reason_map or {}).get(pid,p['checked_date']+' 표시 가격 · 재고는 판매처 확인'))
                    item = None
                    if reactions is not None:
                        token = f'product-{pid}'
                        item = {'kind': 'product', 'product_id': pid, 'brand_id': p['brand_id']}
                        reactions[token] = item
                        card = card.replace('<article ', f'<article data-ch9-reaction="{html.escape(token)}" ', 1)
                    st.html(card)
                    st.button('상품 자세히 보기 ↗',key=prefix+pid,width='stretch',on_click=open_recommendation,
                              args=('product', pid, item))

def cart_context():
    return ss.commerce_mode+':'+(ss.active_brand if ss.commerce_mode=='storefront' else ','.join(sorted(ss.active_participants)))


def commerce_scope():
    return dict(entry_channel=ss.entry_channel, commerce_mode=ss.commerce_mode,
                brand_id=ss.active_brand if ss.commerce_mode == 'storefront' else '',
                participating_brands=','.join(sorted(ss.active_participants)) if ss.commerce_mode != 'storefront' else '')

def current_cart():
    return ss.carts.setdefault(cart_context(),{})

def show_archive(prefix, subset=None):
    codes = subset or CODES
    for offset in range(0, len(codes), 3):
        for col, code in zip(st.columns(3, gap='medium'), codes[offset:offset+3]):
            with col:
                st.html(archive_card(code, CODES.index(code)))
                st.button('착용샷 보기 →', key=prefix+code, width='stretch', on_click=explore, args=(code,))

login_configured, operator_settings = operator_configuration() if not presenting else (False, {})
claims = st.user.to_dict() if login_configured else {}
operator_scope = authorized_scope(claims, operator_settings, BRANDS)
brand_access = operator_scope if operator_scope in BRANDS else None
demo_role = ss.demo_operator_role if presenting else None
if demo_role == 'brand':
    brand_access = ss.demo_operator_brand
demo_platform_role = demo_role == 'platform'
can_view_operator = presenting or operator_scope is not None
if ss.page in OPERATOR_PAGES and not can_view_operator:
    navigate('operator-login')
if demo_role in {'brand', 'platform'} and ss.page in PAGES[3:]:
    navigate('insights')

partner_entries = configured_partner_entries(BRANDS) if not presenting else {}
platform_brands = ss.demo_platform_brands if presenting else {
    brand for entry in partner_entries.values() if entry.channel == 'platform' for brand in entry.brands
}
entry_keys = st.query_params.get_all('test') if not presenting else []
entry_slug = entry_keys[0] if len(entry_keys) == 1 else ''
partner_entry = partner_entries.get(entry_slug)
home_path = '/'
if entry_keys and partner_entry is None:
    st.info('연결된 제휴 테스트를 찾을 수 없어요. 아래에서 ch9.me 테스트를 시작할 수 있어요.')
    st.html('<a href="/" target="_self">ch9.me로 이동 →</a>')
    st.stop()
if not presenting:
    ss.entry_channel = partner_entry.channel if partner_entry else 'direct'
    ss.commerce_mode = 'storefront' if ss.entry_channel == 'storefront' else 'platform'
    ss.active_participants = list(partner_entry.brands) if partner_entry else list(BRANDS)
    if partner_entry:
        home_path += '?' + urlencode({'test': entry_slug})
        if ss.commerce_mode == 'storefront':
            ss.active_brand = partner_entry.brands[0]

is_question = ss.page == PAGES[0] and ss.step != -1
is_home = ss.page == PAGES[0] and ss.step == -1
SHOP = BRANDS[ss.active_brand]['name'] if ss.commerce_mode=='storefront' else 'CH9 SELECT'
with st.container(key='home-header' if is_home else 'site-header'):
    st.html(f'<a class="brand" href="{html.escape(home_path)}" target="_self" style="display:block;color:inherit;text-decoration:none">ch9<em>.me</em><small>A PERSONAL STYLE ARCHIVE</small></a>')
    if not is_question and ss.page not in OPERATOR_PAGES:
        find_col, archive_col, mine_col = st.columns(3)
        find_col.button('추구미 찾기', key='nav_find', width='stretch', on_click=start)
        archive_col.button('추구미 유형 둘러보기', key='nav_archive', width='stretch', on_click=navigate, args=('archive',))
        mine_col.button('내 결과 아카이브', key='nav_mine', width='stretch', on_click=navigate, args=(PAGES[1],))
    if can_view_operator and not is_question:
        if demo_role in {'brand', 'platform'}:
            ops_col, exit_col = st.columns(2)
        else:
            ops_col, tools_col, exit_col = st.columns(3)
        ops_col.button('운영자 인사이트', key='nav_insights', width='stretch', on_click=navigate, args=('insights',))
        if demo_role not in {'brand', 'platform'}:
            with tools_col.popover('운영 도구', width='stretch'):
                if presenting and ss.page in OPERATOR_PAGES:
                    st.button('다른 채널에서 테스트', on_click=navigate, args=(PAGES[0],))
                for i in (3, 4):
                    st.button(PAGES[i][2:],key=f'nav_admin{i}',on_click=navigate,args=(PAGES[i],))
        if presenting and ss.page in OPERATOR_PAGES:
            if demo_platform_role:
                exit_col.button('제휴 플랫폼 테스트 →', type='primary', on_click=start_partner_demo,
                                args=('platform',), width='stretch', disabled=not platform_brands)
            else:
                brand = brand_access or 'sculptor'
                brand_name = '스컬프터' if brand == 'sculptor' else BRANDS[brand]['name']
                exit_col.button(f'{brand_name} 상품 추천 테스트 →', key='sculptor-demo-start', type='primary',
                                on_click=start_partner_demo, args=('storefront', brand), width='stretch')
        elif not presenting:
            exit_col.button('운영자 로그아웃', on_click=st.logout, width='stretch')
st.html('<div class="nav-rule"></div>')
home_content = st.container() if is_home else None
if presenting:
    if ss.page in OPERATOR_PAGES:
        st.info('발표용 화면 · 직접 해본 테스트와 미리 만든 가상 응답을 따로 보여줘요.')
    else:
        demo_caption = st.empty()
    if demo_role == 'owner' and not is_question and ss.page not in OPERATOR_PAGES:
        with st.expander('고객 화면 시연 설정'):
            channels = list(CHANNEL_LABELS)
            ss.entry_channel = st.radio('테스트 유입 채널', channels, index=channels.index(ss.entry_channel),
                                         format_func=CHANNEL_LABELS.__getitem__, horizontal=True, key='demo_channel_choice')
            ss.commerce_mode = 'storefront' if ss.entry_channel == 'storefront' else 'platform'
            if ss.commerce_mode == 'storefront':
                ss.active_brand = st.selectbox('브랜드', list(BRANDS), index=list(BRANDS).index(ss.active_brand),
                                               format_func=lambda brand: BRANDS[brand]['name'], key='merchant_choice')
                SHOP = BRANDS[ss.active_brand]['name']
            elif ss.entry_channel == 'platform':
                SHOP = 'CH9 SELECT'
                ss.demo_platform_brands = ss.active_participants = st.multiselect(
                    '참여 브랜드', list(BRANDS), default=ss.demo_platform_brands,
                    format_func=lambda brand: BRANDS[brand]['name'], key='participant_choice')
            else:
                SHOP = 'CH9 SELECT'
                ss.active_participants = list(BRANDS)
    if ss.page not in OPERATOR_PAGES:
        demo_caption.caption(f'발표용 테스트 · {CHANNEL_LABELS[ss.entry_channel]} · {SHOP}')
if ss.page not in OPERATOR_PAGES and ss.page != 'operator-login' and ss.commerce_mode=='platform' and not ss.active_participants:
    st.info('체험할 참여 브랜드를 하나 이상 골라주세요.')
    st.stop()
page = ss.page
if page not in OPERATOR_PAGES and page != 'operator-login' and 'funnel_browser_id' not in ss:
    fallback = ss.setdefault('funnel_fallback_id', uuid4().hex)
    browser = BROWSER_ID(data={'fallback': fallback}, key='funnel-identity', on_browser_id_change=lambda: None)
    browser_id = valid_browser_id(browser.get('browser_id'))
    if browser_id:
        ss.funnel_browser_id = browser_id
        record_test_start()
view_key = (page, ss.step, ss.preview)
if ss.get('_last_view') != view_key:
    ss._last_view = view_key
    # A newly selected question should open at its heading, not the previous button's scroll position.
    st.iframe(f'''<script data-view="{ss.step}-{PAGES.index(page) if page in PAGES else 9}">
    const main = window.parent.document.querySelector('[data-testid="stMain"]');
    if (main) window.parent.requestAnimationFrame(() => main.scrollTo(0, 0));
    </script>''', height=1, tab_index=-1)

if page == PAGES[0]:
    if ss.step == -1:
        with home_content:
            with st.container(key='home-intro'):
                intro, collage = st.columns([0.85, 1.15], gap='large', vertical_alignment='center')
                with intro:
                    st.html('''<div class="home-copy"><h1>지금, 내가 추구하는<br>패션 캐릭터는?</h1>
<p>끌리는 옷을 고르다 보면,<br>내가 되고 싶은 모습이 보여요.</p></div>''')
                    st.button('1분만에 추구미 찾기 →',key='home_start',type='primary',width='stretch',on_click=start)
                    st.html(f'<p class="ticket-note"><span><small aria-hidden="true">ADMIT ONE</small>{QUESTION_COUNT}문항만 선택하면 테스트 끝</span></p>')
                with collage:
                    st.html(home_mood_collage())
            with st.container(key='home-result-preview'):
                st.html(home_result_preview())
                start_col, archive_col, _ = st.columns([1, 1, 2])
                start_col.button('7문항으로 내 추구미 찾기 →',key='home_preview_start',type='primary',width='stretch',on_click=start)
                archive_col.button('9개 추구미 유형 둘러보기 ↗',key='home_archive',width='stretch',on_click=navigate,args=('archive',))
    elif ss.step == -2:
        st.html('<div style="margin-top:35px" class="eyebrow">BEFORE WE BEGIN / COLOR SETTING</div><div class="question-en" style="margin-top:25px">Your colors. Your way.</div><h1 class="question-title">알고 있는 퍼스널컬러가 있나요?</h1><p class="question-sub">질문 속 옷을 내 퍼스널컬러 팔레트로 조합해 보여드려요.<br>모르면 균형 잡힌 기본 팔레트로 볼 수 있어요. 추구미 점수에는 반영하지 않아요.</p>')
        tone_choice = st.radio('My personal color / 퍼스널컬러', list(TONES), index=list(TONES).index(ss.personal_tone) if ss.tone_confirmed else None, format_func=lambda k: TONES[k]['label'], horizontal=True, key='tone_choice')
        if tone_choice:
            st.html(palette_html(tone_choice))
            st.caption(TONES[tone_choice]['note'])
        st.caption('아우터는 아이보리·베이지·그레이처럼 실제로 자주 입는 색을 우선하고 포인트 컬러는 옷과 소재에 맞게 더해요.')
        if st.button('이 색감으로 시작하기 →', key='tone_continue', type='primary', disabled=tone_choice is None):
            ss.personal_tone, ss.tone_confirmed = tone_choice, True
            ss.step = ss.resume_step
            st.rerun()
        if st.button('← 홈으로', key='tone_home'):
            ss.step=-1
            st.rerun()
    elif ss.step == QUESTION_COUNT:
        with st.container(key='age-step'):
            st.html('<div class="eyebrow">BEFORE YOUR RESULT · 선택 항목</div>'
                    '<h1 class="question-title">나이대를 알려주시겠어요?</h1>'
                    '<p class="question-sub">나이대별 추구미를 집계하는 데만 활용해요. 진단 결과에는 영향을 주지 않아요.</p>')
            age_band = st.radio('나이대 선택', AGE_BANDS, index=None, horizontal=True,
                                label_visibility='collapsed', key='age_band_choice')
            st.button('결과 보기 →', type='primary', key='age_finish', disabled=age_band is None,
                      on_click=finish_quiz, args=(age_band,))
            st.button('건너뛰고 결과 보기', type='tertiary', key='age_skip', on_click=finish_quiz)
            if st.button('← 이전 질문', type='tertiary', key='age_back'):
                ss.step -= 1
                st.rerun()
    else:
        step = ss.step
        st.html(f'<div class="eyebrow quiz-progress-label">THE MOOD FINDER / QUESTION {step+1:02d} OF {QUESTION_COUNT:02d}</div>'+progress(step,QUESTION_COUNT))
        with st.container(key='palette-bar'):
            palette_col, edit_col = st.columns([3,1],vertical_alignment='center')
            palette_col.html(palette_html(ss.personal_tone))
            edit_col.button('색감 변경', key='change_tone', on_click=change_tone, width='stretch')
        if step < len(QUESTIONS):
            q = QUESTIONS[step]
            st.html(f'<div class="question-en">{q["en"].title()}.</div><h1 class="question-title">{q["text"]}</h1><p class="question-sub">오래 고민하지 말고 지금 끌리는 쪽으로.</p>')
            options_key = 'quiz-first-options' if step == 0 else ('quiz-four-options' if len(q['options']) == 4 else 'quiz-options')
            with st.container(key=options_key):
                for i,(col,o) in enumerate(zip(st.columns(len(q['options'])),q['options'])):
                    with col:
                        st.html(question_card(q['id'],i,o['label'],o['tag'],ss.ans.get(q['id'])==o['value'],tone=ss.personal_tone,image=o.get('image')))
                        st.button(f'{o["label"]} 선택 →',key=q['id']+o['value'],width='stretch',on_click=choose,args=(q['id'],o['value']))
        else:
            st.html('<div class="question-en">The finishing touch.</div><h1 class="question-title">한 가지 포인트를 더한다면?</h1><p class="question-sub">지금까지 고른 옷과 가장 가까운 두 스타일이에요. 더 입어보고 싶은 쪽을 골라요.</p>')
            with st.container(key='finishing-options'):
                for col, (value, answer) in zip(st.columns(2), finishing_options(ss.ans).items()):
                    col.button(answer, key='finish_'+value, width='stretch', on_click=choose, args=('Q7',value))
                st.button('둘 다 비슷하게 끌려요', key='finish_skip', on_click=choose, args=('Q7','skip'))
        st.write('')
        back,restart,empty = st.columns([1,1,3])
        if back.button('← 이전 질문',width='stretch'):
            ss.step = -2 if ss.step == 0 else ss.step - 1
            ss.resume_step = max(0,ss.step)
            st.rerun()
        restart.button('처음부터',width='stretch',on_click=start)

elif page == 'archive':
    with st.container(key='mood-archive-heading'):
        st.html(section('The mood archive.', '9가지 패션 추구미'))
    show_archive('archive_')
    st.button('내 추구미 찾기 →',type='primary',on_click=start)

elif page == PAGES[1]:
    r = ss.result
    preview = ss.preview
    if not r and not preview:
        st.html(section('Your next self awaits.', '아직 내 추구미를 찾지 않았어요', '지금 입고 싶은 걸 골라봐요.'))
        st.button('내 추구미 찾기 →',type='primary',on_click=start)
    else:
        view = preview or r['code']
        style_first = view in STYLE_FIRST_LOOKS
        c = CHARACTERS[view]
        result_tone = valid_tone(r.get('personal_tone')) if r and not preview else (ss.personal_tone if ss.tone_confirmed else None)
        mine = bool(r and not preview and view == r['code'])
        reactions = {} if mine and r.get('response_id') and ss.get('reaction_context') == commerce_scope() else None
        heading = '이번 시즌 내 추구미 캐릭터' if mine else 'THE MOOD ARCHIVE'
        hashtags = [f'#{tag}' for tag in RESULT_HASHTAGS[view]]
        mood_tags = ''.join(f'<li>{html.escape(tag)}</li>' for tag in hashtags)
        st.html(f'<header class="result-heading tape-{view}" style="{paper_vars(view)}"><span class="fabric-corner" aria-hidden="true"></span><span class="eyebrow">{heading} · CH. {c["no"]:02d}</span><h1 lang="en">{c["en"]}.</h1><h2>{c["name"]}</h2><ul class="result-mood-tags" aria-label="스타일 분위기">{mood_tags}</ul></header>')
        left,right = st.columns([1.05,1],gap='large')
        with left:
            fitting = fitting_image(view)
            display = '무드보드'
            if fitting:
                display = st.segmented_control(
                    '스타일 이미지 보기', ['착용샷', '무드보드'], default='착용샷',
                    required=True, label_visibility='collapsed', key=f'look_media_{view}',
                    width='stretch',
                )
            show_fitting = display == '착용샷'
            visual = fitting if show_fitting else board_image(view)
            media_label = 'AI 스타일링 예시' if show_fitting else 'AI 무드보드'
            st.html(f'<figure class="result-board"><span class="washi washi-left" aria-hidden="true"></span><div class="result-photo" style="{paper_vars(view)}">{visual}</div><figcaption>{media_label}</figcaption></figure>')
            save_col, share_col = st.columns(2)
            doc = f'<!doctype html><html lang="ko"><meta charset="utf-8"><title>ch9.me — {c["en"]}</title><style>body{{margin:0;background:#f6f5f0;color:#24241f;font-family:Arial,sans-serif}}article{{max-width:420px;margin:24px auto;padding:24px;background:#fff;border:1px solid #ddd}}img{{width:100%}}h1{{font-family:Georgia,serif;font-size:48px;margin:15px 0 5px}}p{{line-height:1.8;font-size:13px}}small{{letter-spacing:2px}}</style><article><small>CH9.ME / 2026 F/W / CH. {c["no"]:02d}</small>{board_image(view)}<h1>{c["en"]}.</h1><p>{c["name"]} · {c["tag"]}</p><p>{c["desc"]}</p><small>FIND YOUR NEXT SELF.</small></article></html>'
            save_col.download_button('추구미 카드 저장 ↓', doc.encode('utf-8'), f'ch9me-{view}-card.html',
                                     mime='text/html', width='stretch', on_click='ignore',
                                     help='HTML 파일로 저장돼요. 브라우저에서 열어 이미지를 캡처할 수 있어요.')
            with share_col.popover('결과 공유용 문구', width='stretch'):
                st.caption('아래 문구를 복사해서 메시지나 게시물에 붙여넣을 수 있어요.')
                st.code(f'이번 시즌 내 추구미는 Ch.{c["no"]} {c["name"]} {" ".join(hashtags)} #내추구미 #ch9me', language=None)
            st.html('<a class="look-jump" href="#recommended-outfit" target="_self">추천 코디 보기 <span aria-hidden="true">↓</span></a>')
        with right:
            tags = ''.join('<span>'+html.escape(x)+'</span>' for x in c['items'].split(', '))
            screen_title, screen_name, screen_cue = SCREEN_REFERENCES[view]
            cues = r.get('evidence', {}).get(view, [])[:3] if mine else []
            choice_summary = ' · '.join(cue.split(' ', 1)[-1] for cue in cues)
            choice_note = (f'<div class="result-note"><h3>이 결과에 반영된 선택</h3>'
                           f'<p>{html.escape(choice_summary)}</p></div>') if choice_summary else ''
            st.html(f'<div class="result-copy"><p class="description">{c["desc"]}</p><div class="result-tags">{tags}</div>'
                    f'<div class="result-note result-reference"><h3>이 스타일의 중심</h3><p>{c["ref"]}</p></div>'
                    f'{choice_note}'
                    f'<div class="result-note"><h3>옷장에 적용하기</h3><p>{c["styling_tip"]}</p></div>'
                    f'<div class="result-note"><h3>영화·드라마 속 스타일 레퍼런스</h3>'
                    f'<p><strong>〈{screen_title}〉 {screen_name}</strong><br>{screen_cue}</p></div></div>')
            if mine:
                scores = r.get('scores', {})
                runner_up = r.get('runner_up') or r.get('sub') or max(
                    (code for code in CODES if code != view and code in scores),
                    key=scores.__getitem__, default=None,
                )
                if runner_up in CHARACTERS:
                    related = CHARACTERS[runner_up]
                    note = '' if r.get('sub') else '<small>내 결과와는 점수 차이가 꽤 나요.</small>'
                    with st.container(key='runner-up-card'):
                        copy_col, action_col = st.columns([3, 1], vertical_alignment='center')
                        copy_col.html(f'<div class="result-alternate"><span>두 번째로 가까운 유형</span>'
                                      f'<strong>{related["name"]}</strong><small lang="en">{related["en"]}</small>{note}</div>')
                        action_col.button('보러가기 ↗', key='view_runner_up', on_click=try_style, args=(runner_up,))
            if preview:
                st.caption('다른 스타일 미리보기')
                if r:
                    st.button('← 내 결과로 돌아가기',on_click=navigate,args=(PAGES[1],))
                else:
                    st.button('내 추구미 찾기 →',type='primary',on_click=start)
            else:
                st.button('추구미 다시 찾기 ↗',on_click=start)
        if mine and not presenting:
            saved = result_row(responses_df(), r.get('response_id'), ss.get('response_row'), r['code'])
            if saved is not None:
                render_result_feedback(RESPONSES, r, ss.get('response_row'), saved)
        if result_tone:
            with st.expander('내 퍼스널컬러 활용하기'):
                st.html(palette_html(result_tone))
                st.html(style_palette_html(view,result_tone))
                st.caption('질문 1~6은 선택한 톤으로 비교하고 캐릭터 무드보드는 스타일 고유의 컬러를 살렸어요. 위 팔레트는 스타일에 퍼스널컬러를 더해볼 컬러 힌트예요.')
        st.html(recommendation_heading(1, '나에게 어울리는 코디' if mine else '이 무드의 추천 코디',
                                       'Recommended Outfit', anchor='recommended-outfit'))
        season, season_label = current_season()
        st.caption(f'지금 입기 좋은 계절 · {season_label} (한국 기준)')
        catalog = seasonal_products(products_df().to_dict('records'), season)
        args = dict(code=view, sub=r['sub'] if mine else None)
        ranked=scored(catalog,**args)
        picks=build_outfit(catalog,**args,mixed=ss.commerce_mode=='platform')
        recommend_key=(cart_context(),view,season)
        if ss.get('_recommend_key')!=recommend_key:
            ss._recommend_key=recommend_key
            agent=RecommendAgent(ss.log)
            agent.note('관찰',f'{SHOP} · {season_label}에 착용할 수 있는 상품 {len(catalog)}개')
            agent.note('판단','현재 계절과 표시 품절 여부 확인 → 대표·보조 스타일과 후기 반영')
            agent.note('행동',f'코디 {len(picks)}개 구성'+(' · 플랫폼 브랜드 조합 고려' if ss.commerce_mode=='platform' else ' · 자사몰 단일 브랜드'))
        if picks:
            look_records=[x['product'] for x in picks]
            st.caption('코디를 참고하고 마음에 드는 아이템을 하나씩 골라보세요.')
            reasons = {
                x['product']['product_id']: outfit_reason(x['product'], view)
                if style_first else recommendation_reason(x)
                for x in picks
            }
            product_grid(look_records,'look_',columns=min(5,len(picks)),reason_map=reasons,reactions=reactions)
            if not any(p['category'] in ['하의','원피스'] for p in look_records):
                st.caption('이 범위에는 맞는 하의가 없어 상의·아우터 레이어링으로 제안해요. 완성 코디는 아니에요.')
            if not any(p['category'] in ['상의','원피스'] for p in look_records):
                st.caption('이 범위에는 맞는 상의가 없어 하의·아우터 조합으로 제안해요. 완성 코디는 아니에요.')
            if not any(p['category']=='신발' for p in look_records):
                st.caption('이 범위에 어울리는 신발이 없어 의류 중심으로 구성했어요.')
            if not any(x['product']['main_code']==view for x in picks):
                st.info('이 유형 상품이 적어서 이 스타일이 일부 섞인 상품으로 코디했어요.')
        else:
            st.info('현재 계절에 맞는 코디 조합이 부족해요. 아래에서 개별 아이템을 볼 수 있어요.')
        st.caption('계절과 스타일은 상품명·사진을 참고해 분류했어요. 최종 가격과 재고는 판매처에서 확인해요.')
        st.html(recommendation_heading(2, '내 추구미 유형의 상품' if mine else '이 추구미 유형의 상품',
                                       f'{c["en"]} Products',
                                       f'Ch.{c["no"]:02d} {html.escape(c["name"])} 유형에 가장 잘 맞는 상품부터 보여드려요.'))
        # Same candidates as before, but this type's own representative items come before sub-tagged ones.
        ranked = sorted(ranked, key=lambda x: x['product']['main_code'] != view)
        categories = sorted({x['product']['category'] for x in ranked})
        with st.container(key='result-product-filter'):
            with st.popover('상품군·가격 필터'):
                category = st.selectbox('상품군', ['전체', *categories], key='result_category')
                budget_label = st.selectbox('상품당 예산', ['상관없음', *(label for label in BUDGETS if label != '상관없음')],
                                            key='result_budget')
        filter_active = category != '전체' or budget_label != '상관없음'
        if filter_active:
            st.caption(f'상품군 {category} · 상품당 예산 {budget_label}')
            product_pool = [x['product'] for x in ranked if x['product']['price'] <= BUDGETS[budget_label]
                            and (category == '전체' or x['product']['category'] == category)]
        else:
            look_families = {(x['product']['brand_id'], x['product'].get('family_key', x['product']['product_id'])) for x in picks}
            product_pool = [x['product'] for x in ranked
                            if (x['product']['brand_id'], x['product'].get('family_key', x['product']['product_id'])) not in look_families]
        more_products=distinct_products(product_pool)[:8]
        more_ids={p['product_id'] for p in more_products}
        more=[x for x in ranked if x['product']['product_id'] in more_ids]
        if more:
            product_grid(more_products,'recommend_',reason_map={x['product']['product_id']:recommendation_reason(x) for x in more},
                         reactions=reactions)
        elif filter_active or not picks:
            st.caption('조건에 맞는 추천 상품이 없어요.')
        else:
            st.caption('현재 조건에 맞는 나머지 상품은 모두 위 코디에 포함되어 있어요.')
        if ss.commerce_mode=='platform':
            st.html(recommendation_heading(3, '내 추구미와 잘 맞는 브랜드', 'Recommended Brands',
                                           '이 계절에 어울리는 참여 브랜드를 추천 순서로 보여드려요.'))
            brand_picks = brand_recommendations(catalog,view)[:3]
            if not brand_picks:
                st.caption('현재 계절에 맞는 연결 상품을 가진 참여 브랜드가 없어요.')
            else:
                with st.container(key='result-brand-grid'):
                    for rank, (col, item) in enumerate(zip(st.columns(3), brand_picks), 1):
                        with col:
                            seller = item['brand_id']
                            card = brand_card(item, view, rank)
                            reaction = None
                            if reactions is not None:
                                token = f'brand-{seller}'
                                reaction = {'kind': 'brand', 'brand_id': seller}
                                reactions[token] = reaction
                                card = card.replace('<article ', f'<article data-ch9-reaction="{html.escape(token)}" ', 1)
                            st.html(card)
                            st.button('브랜드 상품 보기 →',key='recommend_brand_'+seller,width='stretch',on_click=open_recommendation,
                                      args=('brand', seller, reaction))
            with st.expander('Why these brands? / 브랜드 추천 기준'):
                st.write('현재 계절의 수집 상품 중 이 캐릭터와 가까운 상품의 비율과 상품군의 다양성을 함께 봐요.')
                st.caption('카드에 표시한 무드와 상품 매칭은 ch9.me의 편집 기준이에요.')
        if reactions:
            seen = ss.setdefault('reaction_seen', set())
            unrecorded = [token for token in reactions if ('impression', token) not in seen and ('click', token) not in seen]
            if unrecorded:
                tracker = VISIBILITY_TRACKER(data={'tokens': unrecorded}, key=f'reactions-{r["response_id"]}',
                                             on_seen_change=lambda: None)
                visible = tracker.get('seen')
                if isinstance(visible, list):
                    save_reactions({token: reactions[token] for token in visible[:len(reactions)]
                                    if isinstance(token, str) and token in reactions}, 'impression')
        with st.expander('같은 모델의 다른 룩 보기'):
            for offset in range(0,9,3):
                for col,code in zip(st.columns(3),CODES[offset:offset+3]):
                    with col:
                        st.html(archive_card(code,CODES.index(code)))
                        st.button(CHARACTERS[code]['name']+' 보기 ↗',key='try_'+code,width='stretch',
                                  on_click=try_style,args=(code,))

elif page == 'product':
    if st.button('← 이전 화면',key='product_back'):
        ss.page=ss.get('product_return',PAGES[1])
        st.rerun()
    selected=products_df()
    selected=selected[selected['product_id']==ss.get('product_id','')]
    if selected.empty:
        st.info('현재 선택한 브랜드 범위에 없는 상품이에요. 체험 모드를 확인해주세요.')
    else:
        p=selected.iloc[0].to_dict()
        photo_col,info_col=st.columns([1,1.15],gap='large')
        photo_col.html(product_photo(p,cls='detail-photo'))
        with info_col:
            detail_fit=' · '+p['fit'] if p['fit']!='미확인' else ''
            st.html('<div class="item-detail"><span class="eyebrow">'+html.escape(p['brand_name'])+'</span><h1>'+html.escape(p['name'])+'</h1><strong>₩'+f'{int(p["price"]):,}'+'</strong><p>'+html.escape(p.get('color_name',p['color']))+html.escape(detail_fit)+'</p></div>')
            if p['sold_out']:
                st.warning('수집 당시 품절로 표시된 상품이에요. 현재 판매 상태는 판매처에서 확인해요.')
            seller_url=p.get('product_url')
            if isinstance(seller_url,str) and seller_url.startswith(('https://','http://')):
                st.link_button(p['source_platform']+'에서 보기 ↗',seller_url,type='primary')
            st.caption('색상·사이즈·최종 가격과 재고는 판매처에서 확인해요.')
            st.write('중심 스타일 · '+label(p['main_code']))
            with st.expander('상품 정보와 추천 기준'):
                if p.get('sub_code'):
                    st.caption('보조 스타일 · '+CHARACTERS[p['sub_code']]['name'])
                if p.get('style_tags'):
                    st.caption('편집 태그 · '+' / '.join(p['style_tags']))
                st.caption(f'{p["source_platform"]} · {p["source_label"]} · {p["checked_date"]} 확인')
                if p.get('source_rank'):
                    st.caption(f'수집 당시 해당 브랜드 내 판매순 {int(p["source_rank"])}위')
                if p['review_display']!='미수집':
                    st.write('리뷰 · '+p['review_display'])
                sold=[v['label'] for g in p['source_options'] for v in g['values'] if v['sold_out_label']]
                if sold:
                    st.caption('수집 당시 품절 표시 · '+', '.join(sold))
                if p.get('coupon_note'):
                    st.caption('공식몰 표시 · '+p['coupon_note'])
                st.caption('상품명과 수집 정보를 바탕으로 ch9.me가 스타일을 분류했어요.')

elif page == 'brand':
    brand=ss.brand_view
    data=products_df()
    data=data[data['brand_id']==brand]
    if data.empty:
        st.info('현재 체험에 참여하지 않는 브랜드예요. 참여 브랜드를 확인해주세요.')
    else:
        b=BRANDS[brand]
        st.html(section(b['name']+'.',b['ko'],b['tagline']))
        codes=' · '.join(CHARACTERS[c]['name'] for c in b['codes'])
        st.caption('수집 상품에 연결한 무드 · '+codes+' · ch9.me 임시 분류')
        evidence=b.get('rank_evidence')
        if evidence:
            st.caption(f'선정 참고 · 무신사 여성 / {evidence["category"]} / 실시간 브랜드 {evidence["rank"]}위 · 2026.12.02 확인. 전체 매출 순위가 아니에요.')
        category=st.selectbox('카테고리',['전체']+sorted(data['category'].unique().tolist()),key='brand_category')
        if category!='전체':
            data=data[data['category']==category]
        product_grid(data.to_dict('records'),'brand_page_')
    st.button('← 내 추구미로',on_click=navigate,args=(PAGES[1],))

elif page == 'catalog':
    st.html(section('The style edit.',SHOP+' 상품 둘러보기',f'9 moods · {len(BRANDS)} brands · 합리적인 가격부터 만나보세요.'))
    with st.expander('Style directory / 9개 스타일과 브랜드'):
        for code,edit in STYLE_BRANDS.items():
            names=' · '.join(BRANDS[b]['name'] for b in edit['brands'])
            st.write('**'+edit['name']+'** · '+names)
    style=st.pills('추구미별 상품',['전체']+CODES,default='전체',format_func=lambda c: '전체' if c=='전체' else CHARACTERS[c]['name'],key='catalog_style')
    data=products_df()
    if style and style!='전체':
        data=data[data['main_code']==style]
        names=[BRANDS[b]['name'] for b in STYLE_BRANDS[style]['brands'] if b in set(data['brand_id'])]
        st.caption(CHARACTERS[style]['name']+' · '+' / '.join(names))
    category=st.selectbox('카테고리',['전체']+sorted(data['category'].unique().tolist()),key='catalog_category')
    if category!='전체':
        data=data[data['category']==category]
    price_col,sort_col=st.columns(2)
    price_limit=price_col.selectbox('상품당 예산',list(BUDGETS),index=0,key='catalog_budget')
    sort_order=sort_col.selectbox('정렬',['후기 많은 순','낮은 가격순'],key='catalog_sort')
    data=data[data['price']<=BUDGETS[price_limit]].copy()
    data['_reviews']=data['review_count'].fillna(0)
    data=data.sort_values(['_reviews','price'],ascending=[False,True]) if sort_order=='후기 많은 순' else data.sort_values(['price','_reviews'],ascending=[True,False])
    st.caption(f'{len(data)}개 상품 · 확인된 후기 수 기준. 만+·천+는 판매처의 축약 표기를 유지하며 후기 미확인 상품은 뒤에 보여요.')
    product_grid(data.to_dict('records'),'catalog_')

elif page == 'bag':
    st.html(section('Your bag.',SHOP+' 장바구니','데모 전용 · 실제 주문·결제가 발생하지 않아요.'))
    bag=current_cart()
    lookup={p['product_id']:p for p in products_df().to_dict('records')}
    total=0
    if not bag:
        st.info('아직 담긴 상품이 없어요. 코디나 추천 상품의 상세 화면에서 담아보세요.')
    for line,count in list(bag.items()):
        pid,size=line.split('|',1)
        p=lookup.get(pid)
        if p is None:
            continue
        col_photo,col_desc,col_action=st.columns([1,2,1])
        col_photo.html(product_photo(p))
        col_desc.markdown('**'+p['brand_name']+' · '+p['name']+'**')
        col_desc.write(f'{size} / {count}개 · ₩{int(p["price"])*count:,}')
        if col_action.button('Remove / 삭제',key='remove_'+line):
            del bag[line]
            st.rerun()
        total+=int(p['price'])*count
    if bag:
        st.metric('상품 합계',f'₩{total:,}')
        st.caption('배송비·할인은 계산하지 않은 데모 합계입니다. 실제 서비스에서는 판매처 장바구니·주문 API로 연결합니다.')
    st.button('추천으로 돌아가기',on_click=navigate,args=(PAGES[1],))

elif page == 'operator-login':
    st.title('운영자 로그인')
    st.caption('권한이 있는 운영자 계정으로 로그인하면 인사이트를 볼 수 있어요.')
    if not login_configured:
        st.info('이 미리보기에는 운영자 로그인 제공자가 아직 연결되지 않았어요.')
    elif claims.get('is_logged_in'):
        if operator_scope:
            st.button('운영자 인사이트 열기', on_click=navigate, args=('insights',))
        else:
            st.info('이 계정에 유효한 운영자 권한이 없어요.')
            st.button('로그아웃 후 다른 계정 사용', on_click=st.logout)
    else:
        st.button('운영자 계정으로 로그인', type='primary', on_click=st.login)

elif page == 'insights':
    if presenting:
        st.radio('발표용 운영자 역할', list(DEMO_OPERATOR_ROLES), format_func=DEMO_OPERATOR_ROLES.__getitem__,
                 index=list(DEMO_OPERATOR_ROLES).index(demo_role), horizontal=True,
                 key='demo_role_picker', on_change=select_demo_role)
        if demo_role == 'brand':
            st.selectbox('시연할 담당 브랜드', list(BRANDS), format_func=lambda brand: BRANDS[brand]['name'],
                         index=list(BRANDS).index(brand_access), key='demo_brand_picker', on_change=select_demo_brand)
            st.caption('시연할 계정을 고르는 설정이에요. 아래 인사이트에서는 배정된 브랜드만 볼 수 있어요.')
        elif demo_platform_role:
            names = ', '.join(BRANDS[brand]['name'] for brand in platform_brands)
            st.caption(f'시연용 제휴 플랫폼 계정 · 참여 브랜드 {names}' if names else '시연용 제휴 플랫폼 계정 · 참여 브랜드 없음')
    insight_scope = render_operator_insights(
        all_products_df().to_dict('records'), [] if presenting else responses_df().to_dict('records'),
        brand_access or ss.active_brand, BRANDS, ss.entry_channel if presenting else 'direct',
        ss.pop('insight_return_scope', None), brand_restriction=brand_access, presentation=presenting,
        platform_brands=platform_brands, platform_restricted=demo_platform_role,
        reaction_events=ss.get('demo_reaction_events', []) if presenting else read_activity(RECOMMENDATION_ACTIVITY),
        demo_reaction_audience=ss.get('demo_reaction_audience', []),
        test_starts=ss.get('demo_test_starts', []) if presenting else read_activity(TEST_STARTS),
    )
    st.button('선택한 범위의 상세 진단 리포트 보기 →', key='insight_report',
              on_click=open_insight_report, args=(insight_scope,))

elif page == PAGES[2]:
    scope = ss.get('insight_report_scope')
    outside_platform = (demo_platform_role and scope and
                        (scope[1] != 'platform' or (scope[0] is not None and scope[0] not in platform_brands)))
    if not scope or (brand_access and scope[0] != brand_access) or outside_platform or (scope[3] and not presenting):
        st.info('운영자 인사이트에서 볼 수 있는 범위를 선택해 주세요.')
        st.stop()
    brand_id, audience_mode, budget_labels, use_demo, age_band = scope
    report_name = BRANDS[brand_id]['name'] if brand_id else '참여 브랜드 전체' if demo_platform_role else '전체 브랜드'
    season, season_label = current_season()
    catalog = all_products_df()
    if brand_id:
        catalog = catalog[catalog['brand_id'] == brand_id]
    elif audience_mode == 'platform':
        catalog = catalog[catalog['brand_id'].isin(platform_brands)]
    budgets = {category: BUDGETS[label] for category, label in budget_labels.items()}
    eligible = available_in_budgets(seasonal_products(catalog.to_dict('records'), season), budgets)
    report_products = pd.DataFrame(eligible, columns=catalog.columns)
    if presenting:
        records = ss.get('demo_reaction_audience', [])
        if demo_platform_role:
            records = demo_platform_records(records, platform_brands)
        resp = pd.DataFrame(demo_responses(brand_id, age_band) if use_demo else list(
            audience_responses(records, brand_id, audience_mode, age_band)))
    else:
        resp = pd.DataFrame(list(audience_responses(responses_df().to_dict('records'), brand_id, audience_mode, age_band)))
    st.title(f'{report_name} 쇼핑몰 진단 리포트')
    audience_label = CHANNEL_LABELS[audience_mode]
    if age_band:
        audience_label += f' · {age_band}'
    budget_summary = ' · '.join(f'{category} {label}' for category, label in budget_labels.items())
    st.caption(f'{audience_label} · 추천 상품 기준 {season_label} · {budget_summary}')
    if use_demo:
        st.info(f'가상 응답 {len(resp)}건 · 나이대 포함')
    st.button('← 운영자 인사이트로 돌아가기', on_click=back_to_insights)
    gap = st.slider('부족·과잉으로 볼 비율 차이 (%p)', 3, 10, 5)
    st.caption('구매 전환율 · 미측정. 판매처 주문 데이터가 연결되면 집계할 수 있어요.')
    if resp.empty:
        st.info('선택한 범위에 완료 응답이 없어요.')
        st.stop()
    rep = ReportAgent(ss.log).run(report_products, resp, gap_pt=gap)
    t = rep["table"]
    k1, k2, k3, k4 = st.columns(4)
    k1.metric('가상 응답' if use_demo else '집계 응답', f"{rep['n']}건")
    k2.metric("구매 전환율", "미측정")
    k3.metric("공급 부족 유형", f"{(t['진단'] == '공급 부족').sum()}개")
    k4.metric("공급 과잉 유형", f"{(t['진단'] == '공급 과잉').sum()}개")
    if not rep["reliable"] and not use_demo:
        st.warning("참여자가 100명 미만이라 진단을 참고용으로만 보세요.")
    st.info("**요약** · " + rep["summary"])

    st.subheader("고객 추구미 분포와 상품 구성 비교")
    chart = t[["손님 비율(%)", "상품 비율(%)"]].rename(columns={"손님 비율(%)": "고객 비율(%)"})
    chart.index = [f"{c} {CHARACTERS[c]['name']}" for c in chart.index]
    st.bar_chart(chart, stack=False, color=["#2B3A67", "#C9CED8"], horizontal=True, height=380)

    st.subheader("유형별 진단")
    st.dataframe(t.reset_index(drop=True).rename(columns={"캐릭터": "유형", "손님 비율(%)": "고객 비율(%)"}), width="stretch", hide_index=True,
                 column_config={"진단": st.column_config.TextColumn(width="small")})

    st.subheader("AI 제안")
    for _, a in rep["actions"].iterrows():
        st.markdown(f"- **[{a['유형']}] {a['캐릭터']}** — {a['제안']}")

    st.subheader("⑤ 시즌 에이전트 · 다음 시즌 재방문 알림 초안")
    st.dataframe(SeasonAgent(ss.log).run(resp), width="stretch", hide_index=True)
    st.download_button("리포트 CSV 받기", t.to_csv(encoding="utf-8-sig").encode("utf-8-sig"), "ch9me_report.csv")

# ---------------------------------------------------------------------------
# ④ 상품 태깅 에이전트
# ---------------------------------------------------------------------------
elif page == PAGES[3]:
    st.title("상품 태깅 에이전트")
    st.caption('원본 상품 정보는 바꾸지 않고 보기만 해요. 무드 태그는 ch9.me가 임시로 붙인 분류예요.')
    catalog = all_products_df()
    if brand_access:
        catalog = catalog[catalog['brand_id'] == brand_access]
    st.dataframe(catalog[['brand_name','name','category','price','main_code','sub_code','tagged_by']],hide_index=True,width='stretch')
    st.stop()

# ---------------------------------------------------------------------------
# ⑤ 에이전트·모델 설명
# ---------------------------------------------------------------------------
else:
    st.title("에이전트·모델 설명")
    st.markdown(f"**작동 흐름** · 고객 {QUESTION_COUNT}문항 → 진단 엔진 → ② 추천 → ③ 무드 필름 → 공유 / "
                "사장님: ① 태깅 → 상품 데이터 → ④ 진단 리포트 → ⑤ 시즌 알림 → 다시 고객")
    st.subheader("AI 에이전트 5개")
    st.dataframe(pd.DataFrame([dict(에이전트=a.name, 목표=a.goal) for a in AGENTS]), width="stretch", hide_index=True)

    st.subheader("독립된 9개 스타일")
    st.dataframe(pd.DataFrame([
        dict(번호=CHARACTERS[c]['no'],스타일=CHARACTERS[c]['name'],
             구별기준=CHARACTERS[c]['ref'],대표아이템=CHARACTERS[c]['items']) for c in CODES
    ]),hide_index=True,width='stretch')
    st.caption("ch9.me가 추구미를 찾기 쉽게 직접 고른 9가지 분류예요. 모든 패션 스타일을 다 담은 표준 분류는 아니에요.")
    st.subheader("진단 방식")
    st.write("Q1~Q6의 점수는 유형마다 나올 수 있는 범위가 달라서, 유형별 평균과 편차로 맞춘 뒤 비교합니다. Q7은 가장 높은 두 후보의 차이가 1.5점 미만일 때 선택한 후보에 1.5점을 더합니다.")
    st.caption("결과에 두 번째로 가까운 유형을 보여줘요. 점수 차가 3점 이내이고 두 번째 유형에도 선택 근거가 있으면 상품 추천에도 이 유형을 참고해요.")
    st.caption("퍼스널컬러·상황·상품당 예산은 진단 점수와 분리합니다. 분류를 지금 9개로 바꾸기 전에 받은 응답은 따로 둡니다.")
    with st.expander("질문별 채점표"):
        st.dataframe(pd.DataFrame([
            dict(질문=q['id'],선택지=o['label'],스타일=CHARACTERS[c]['name'],가산점=points)
            for q in QUESTIONS for o in q['options'] for c,points in o['scores'].items()
        ]),hide_index=True,width='stretch')
    st.subheader("상품 추천 가중치")
    st.table(pd.DataFrame([WEIGHTS],index=["점수"]).rename(columns={"대표 캐릭터": "대표 유형", "보조 캐릭터": "보조 유형"}))
    st.caption("결과 추천은 한국 기준 현재 계절과 상품당 예산을 적용합니다. 품절로 표시된 상품을 빼고 대표·보조 유형에 맞는 후보를 고른 뒤 후기 수와 적합 점수를 반영합니다.")
    st.caption("유틸리티·워크웨어·글램 같은 보조 태그가 있어도 9개 유형 밖의 새 유형은 만들지 않아요. 상품명과 수집 정보만 보고 붙인 태그라 사진·상세설명과 맞는지 확인해 주세요.")

    st.subheader("사람이 확인하는 지점")
    st.markdown("""
- 태깅 확신도 50% 미만 → 사장님 검토 후 승인
- 무드 필름과 시즌 알림 → 사장님 승인 후 게시·발송
- 참여 100명 미만 → 진단 리포트를 참고용으로 표시
- 실제 상품 사진은 변경하지 않음. 기존 AI 무드 이미지만 일부 재편집
- 실제 상품은 수집 시점 정보이며, 진단 응답은 별도의 로컬 CSV에 저장. 개인정보 입력은 받지 않음""")

    st.subheader("에이전트 활동 기록 (이번 세션)")
    if ss.log:
        st.dataframe(pd.DataFrame(ss.log[::-1]), width="stretch", hide_index=True)
    else:
        st.caption("아직 기록이 없어요. 다른 화면을 써 보면 여기에 쌓여요.")

if not presenting and page not in OPERATOR_PAGES and not is_question and page != 'operator-login':
    catalog_col, login_col = st.columns(2)
    catalog_col.button('전체 상품 보기', key='nav_bag', type='tertiary', on_click=navigate, args=('catalog',))
    if operator_scope is None:
        login_col.button('운영자 로그인', key='nav_operator_login', type='tertiary',
                         on_click=navigate, args=('operator-login',))
st.html(f'<div class="footer"><span>ch9.me — A PERSONAL STYLE ARCHIVE</span><span>2026 F/W · {SHOP} · 실제 상품 프로토타입</span><span>COLLECTED, NOT DEFINED.</span></div>')
