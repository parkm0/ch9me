"""Anonymous browser-level funnel for newly tracked test starts."""

from uuid import UUID

import streamlit as st

from traffic_channels import CHANNEL_LABELS, matches_test_channel


BROWSER_ID = st.components.v2.component(
    'anonymous_funnel_browser',
    js="""
    export default function ({data, setStateValue}) {
        const key = 'ch9.funnel.browser.v1';
        let id = data.fallback;
        try {
            const saved = localStorage.getItem(key);
            if (saved && /^[a-f0-9]{32}$/.test(saved)) {
                id = saved;
            } else {
                localStorage.setItem(key, id);
            }
        } catch {
            // A browser with storage disabled can still be counted once per session.
        }
        setStateValue('browser_id', id);
    }
    """,
)


def valid_browser_id(value):
    if not isinstance(value, str) or len(value) != 32:
        return None
    try:
        return UUID(hex=value).hex
    except ValueError:
        return None


def funnel_counts(starts, completions, clicks, brand_id, channel):
    browsers = {}
    for row in starts:
        browser = valid_browser_id(row.get('browser_id'))
        attempt = row.get('response_id')
        if browser and attempt and matches_test_channel(row, brand_id, channel):
            browsers.setdefault(attempt, browser)
    completed_attempts = {row.get('response_id') for row in completions
                          if matches_test_channel(row, brand_id, channel)} & browsers.keys()
    clicked_attempts = {row.get('response_id') for row in clicks
                        if row.get('kind') == 'product' and row.get('event') == 'click'
                        and (not brand_id or row.get('brand_id') == brand_id)} & completed_attempts
    return (len(set(browsers.values())),
            len({browsers[attempt] for attempt in completed_attempts}),
            len({browsers[attempt] for attempt in clicked_attempts}))


def render_test_funnel(starts, completions, clicks, brand_id, audience_mode, presentation):
    started, completed, clicked = funnel_counts(starts, completions, clicks, brand_id, audience_mode)
    st.subheader('이 탭에서 직접 해본 테스트' if presentation else '테스트 시작부터 상품 상세까지')
    if presentation:
        st.caption('위에서 고른 브랜드와 채널의 체험 기록이에요. 가상 응답은 아래에서 따로 볼 수 있어요.')
        if not started:
            st.info('이 탭에서 이 브랜드·채널의 테스트를 시작하면 0명에서 바뀌어요.')
    else:
        st.caption('위에서 고른 브랜드와 채널의 누적 기록이에요.')
    columns = st.columns(3)
    columns[0].metric('01 테스트 시작', f'{started:,}명')
    columns[1].metric('02 테스트 완료', f'{completed:,}명',
                      help=f'시작 대비 완료율 {completed / started:.0%}' if started else None)
    columns[2].metric('03 상품 상세 클릭', f'{clicked:,}명',
                      help=f'완료 대비 상품 상세 클릭률 {clicked / completed:.0%}' if completed else None)
    notes = ['같은 브라우저는 단계마다 한 번만 세어요. 이 숫자에는 나이대 필터가 적용되지 않아요.']
    if brand_id and audience_mode != 'storefront':
        notes.append('상세 클릭은 이 브랜드의 추천 상품을 연 경우예요.')
    if not started and not presentation:
        notes.append('퍼널 기록을 시작한 이후의 테스트부터 표시해요.')
    st.caption(' '.join(notes))


def render_channel_comparison(starts, completions, clicks, brand_id, channels):
    with st.expander('채널별 숫자 한눈에 보기'):
        rows = []
        for channel, label in CHANNEL_LABELS.items():
            if channel in channels:
                numbers = tuple(f'{number:,}명' for number in funnel_counts(starts, completions, clicks, brand_id, channel))
            else:
                numbers = ('연결 없음',) * 3
            rows.append(dict(zip(('유입 채널', '테스트 시작', '테스트 완료', '상품 상세 클릭'), (label, *numbers))))
        st.table(rows)
