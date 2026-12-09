"""Record recommendation interactions and aggregate them within an operator's scope."""

from collections import defaultdict
from datetime import datetime, timezone
import json
import logging
from threading import Lock

import streamlit as st

from commerce import BRANDS
from recommender import CHARACTERS, CODES


ACTIVITY_LOCK = Lock()
LOG = logging.getLogger(__name__)

VISIBILITY_TRACKER = st.components.v2.component(
    'recommendation_visibility',
    js="""
    export default function ({ data, setStateValue }) {
        const seen = new Set();
        const targets = new Set(data.tokens);
        const observed = new Set();
        let report;
        const observer = new IntersectionObserver(entries => {
            for (const entry of entries) {
                if (entry.intersectionRatio < 0.35 || document.hidden) continue;
                const token = entry.target.dataset.ch9Reaction;
                seen.add(token);
                observer.unobserve(entry.target);
                observed.delete(entry.target);
            }
            if (seen.size && !report) {
                report = setTimeout(() => {
                    report = undefined;
                    setStateValue('seen', [...seen]);
                }, 120);
            }
        }, { threshold: 0.35 });
        function collect() {
            for (const card of observed) {
                if (card.isConnected && !document.hidden) continue;
                observer.unobserve(card);
                observed.delete(card);
            }
            if (document.hidden) return;
            for (const card of document.querySelectorAll('[data-ch9-reaction]')) {
                const token = card.dataset.ch9Reaction;
                if (!targets.has(token) || seen.has(token) || observed.has(card)) continue;
                observer.observe(card);
                observed.add(card);
            }
        }
        const mutations = new MutationObserver(collect);
        mutations.observe(document.body, {childList: true, subtree: true});
        document.addEventListener('visibilitychange', collect);
        collect();
        return () => {
            clearTimeout(report);
            observer.disconnect();
            mutations.disconnect();
            document.removeEventListener('visibilitychange', collect);
        };
    }
    """,
)


def append_activity(path, events):
    if not events:
        return True
    try:
        with ACTIVITY_LOCK, path.open('a', encoding='utf-8') as output:
            output.write(''.join(json.dumps(event, ensure_ascii=False) + '\n' for event in events))
    except OSError:
        LOG.exception('Could not save recommendation activity')
        return False
    return True


def read_activity(path):
    with ACTIVITY_LOCK:
        try:
            lines = path.read_text(encoding='utf-8').splitlines()
        except FileNotFoundError:
            return []
    events = []
    for line in lines:
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            LOG.warning('Skipped an incomplete recommendation activity record')
    return events


def reaction_event(response_id, event, item):
    return {
        'response_id': response_id, 'event': event, **item,
        'created_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
    }


def reaction_totals(events, audience, brand_id, style):
    """Count each recommendation once per response, including across result sections."""
    eligible = {row['response_id'] for row in audience if row.get('response_id') and row.get('code') == style}
    products, product_brands, brand_cards = (defaultdict(lambda: [set(), set()]) for _ in range(3))
    for row in events:
        response_id = row['response_id']
        seller = row['brand_id']
        if response_id not in eligible or (brand_id and seller != brand_id):
            continue
        groups = [(brand_cards, seller)] if row['kind'] == 'brand' else [
            (products, row['product_id']), (product_brands, seller),
        ]
        for group, key in groups:
            exposed, clicked = group[key]
            exposed.add(response_id)
            if row['event'] == 'click':
                clicked.add(response_id)
    return products, product_brands, brand_cards


def render_reaction_table(groups, title, label, click_label, presentation):
    st.markdown(f'**{title}**')
    if not groups:
        st.caption('이 범위에 기록된 추천 반응이 없어요.')
        return
    rows = []
    for item, (exposed, clicked) in sorted(
        groups.items(), key=lambda pair: (-len(pair[1][1]), -len(pair[1][0]), label(pair[0]))
    ):
        row = {'이름': label(item)}
        if presentation:
            row[f'{click_label} / 노출'] = f'{len(clicked):,}건 / {len(exposed):,}건'
        else:
            row.update({click_label: len(clicked), '노출 응답 수': len(exposed), '클릭률': len(clicked) / len(exposed)})
        rows.append(row)
    columns = {'클릭률': st.column_config.NumberColumn(format='percent')} if not presentation else {}
    st.dataframe(rows, hide_index=True, width='stretch', column_config=columns)


def render_recommendation_activity(events, audience, catalog, brand_id, audience_mode, presentation):
    st.subheader('이 탭에서 본 상품과 클릭' if presentation else '추천 상품·브랜드 반응')
    st.caption('카드의 35% 이상이 보이면 노출로 기록해요. 같은 테스트에서 반복 노출·클릭은 한 번으로 세어요.')
    if presentation:
        st.caption('이 탭에서 직접 체험한 시연 반응이에요. 가상 응답 통계와 실제 운영 기록에 합산하지 않아요.')
    if not events or not audience:
        msg = ('상품 추천 테스트를 완료한 뒤 상품 카드를 보거나 상세를 눌러보세요.'
               if presentation else '이 범위에 집계할 추천 반응이 아직 없어요. 기록 시작 이후의 결과 화면부터 집계해요.')
        st.info(msg)
        return
    counts = {code: 0 for code in CODES}
    for row in audience:
        if row.get('code') in counts:
            counts[row['code']] += 1
    style = st.selectbox('추구미 유형', CODES, index=CODES.index(max(counts, key=counts.get)),
                         format_func=lambda code: CHARACTERS[code]['name'], key='reaction_style')
    products, product_brands, brand_cards = reaction_totals(events, audience, brand_id, style)
    names = {p['product_id']: f'{p["name"]} · {p["brand_name"]}' for p in catalog}
    brand_name = lambda seller: BRANDS.get(seller, {}).get('name', seller)
    product_tab, brand_tab = st.tabs(['상품별 반응', '브랜드별 반응'])
    with product_tab:
        render_reaction_table(products, '추천 상품', lambda pid: names.get(pid, pid), '상품 상세 클릭', presentation)
    with brand_tab:
        render_reaction_table(product_brands, '브랜드 상품 반응', brand_name, '상품 상세 클릭', presentation)
        st.caption('같은 테스트에서 한 브랜드의 상품을 여러 개 보거나 눌러도 해당 브랜드에 한 번으로 집계해요.')
        if audience_mode != 'storefront':
            render_reaction_table(brand_cards, '추천 브랜드 카드 반응', brand_name, '브랜드 상품 보기 클릭', presentation)
