from collections import Counter
from html import escape

import streamlit as st

from commerce import BRANDS, available, scored
from recommender import BUDGETS, CHARACTERS, TAXONOMY_VERSION
from response_store import AGE_BANDS
from result_feedback import FIT_LABELS
from recommendation_activity import render_recommendation_activity
from test_funnel import render_channel_comparison, render_test_funnel
from traffic_channels import CHANNEL_LABELS, demo_platform_records, matches_test_channel
from seasonality import current_season, seasonal_products


CATEGORIES = ('상의', '하의', '아우터')
OVERVIEW_CATEGORIES = (*CATEGORIES, '원피스', '신발', '잡화')
PLATFORM_SCOPE = 'platform_all'
# Synthetic distributions in AGE_BANDS order, independent of stored responses.
DEMO_AGE_COUNTS = {
    'sculptor': {
        'BR': (8, 14, 15, 6, 3, 1, 1), 'NR': (1, 3, 6, 6, 3, 2, 1),
        'BC': (3, 4, 4, 2, 1, 1, 1), 'NE': (2, 4, 3, 2, 1, 1, 1),
    },
    None: {
        'SE': (4, 8, 8, 4, 2, 1, 1), 'NC': (1, 3, 5, 5, 4, 3, 1),
        'BC': (3, 4, 3, 2, 2, 1, 1), 'SR': (1, 2, 3, 3, 2, 2, 1),
        'BR': (3, 4, 2, 1, 1, 1, 0), 'NR': (0, 2, 2, 2, 2, 1, 1),
        'BE': (0, 1, 2, 2, 1, 1, 1), 'SC': (1, 2, 1, 1, 0, 1, 0),
        'NE': (0, 1, 1, 1, 0, 1, 0),
    },
}


def demo_responses(brand_id, age_band=None):
    return [
        {'code': code, 'age_band': band, 'tried': ''}
        for code, distribution in DEMO_AGE_COUNTS.get(brand_id, {}).items()
        for band, count in zip(AGE_BANDS, distribution, strict=True)
        if age_band is None or age_band == band
        for _ in range(count)
    ]


def available_in_budgets(products, budgets):
    return [p for p in available(products)
            if p['category'] in budgets and p['price'] <= budgets[p['category']]]


def catalog_coverage(products, budget):
    """Count recommendable listings by style, using the storefront's eligibility rules."""
    budgets = dict.fromkeys(CATEGORIES, budget) if isinstance(budget, int) else budget
    coverage = {}
    for code in CHARACTERS:
        candidates = [row['product'] for row in scored(products, code)]
        counts = Counter(p['category'] for p in available_in_budgets(candidates, budgets))
        coverage[code] = (counts, candidates)
    return coverage


def audience_responses(responses, brand_id, audience_mode, age_band=None):
    """Yield completed tests for the selected brand and entry channel."""
    for row in responses:
        if (row.get('source') != '실제' or row.get('code') not in CHARACTERS
                or row.get('taxonomy_version') != TAXONOMY_VERSION):
            continue
        if age_band is not None and row.get('age_band') != age_band:
            continue
        if audience_mode is None or matches_test_channel(row, brand_id, audience_mode):
            yield row


def completed_style_counts(responses, brand_id, audience_mode):
    return Counter(row['code'] for row in audience_responses(responses, brand_id, audience_mode))


def age_style_counts(responses):
    counts = {band: Counter() for band in AGE_BANDS}
    for row in responses:
        band = row.get('age_band')
        if band == '그 외':
            counts.setdefault(band, Counter())
        if band in counts:
            counts[band][row['code']] += 1
    return counts


def age_band_label(band):
    return '그 외 (기존 응답)' if band == '그 외' else band


def render_age_breakdown(groups, use_demo=False):
    with st.expander('나이대별 응답 수와 추구미 보기'):
        rows = []
        for band, styles in groups.items():
            leading = ' · '.join(f'{CHARACTERS[code]["name"]} {count}건' for code, count in styles.most_common(3))
            rows.append(f'<tr><th scope="row">{escape(age_band_label(band))}</th><td>{styles.total()}건</td>'
                        f'<td>{escape(leading) if leading else "—"}</td></tr>')
        response_label = '가상 응답' if use_demo else '완료 응답'
        st.html('<table class="insight-table insight-age" aria-label="나이대별 응답 수와 상위 추구미">'
                f'<thead><tr><th scope="col">나이대</th><th scope="col">{response_label}</th>'
                f'<th scope="col">많이 나온 추구미</th></tr></thead><tbody>{"".join(rows)}</tbody></table>')


def result_feedback_counts(responses):
    ratings = Counter()
    directions = Counter()
    for row in responses:
        fit = row.get('result_fit')
        if fit not in FIT_LABELS:
            continue
        ratings[fit] += 1
        actual = row['code']
        preferred = row.get('preferred_style')
        if fit == 'mismatch' and preferred in CHARACTERS and preferred != actual:
            directions[(actual, preferred)] += 1
    return ratings, directions


def render_result_feedback_insights(responses):
    st.subheader('결과 적합도와 고객이 대신 고른 유형')
    ratings, directions = result_feedback_counts(responses)
    count = ratings.total()
    if not count:
        st.caption('선택한 범위에 아직 실제 결과 평가가 없어요.')
        return

    received, matched, mismatched = st.columns(3)
    received.metric('평가 참여', f'{count} / {len(responses)}건')
    matched.metric(FIT_LABELS['match'], f'{ratings["match"] / count:.0%}')
    mismatched.metric(FIT_LABELS['mismatch'], f'{ratings["mismatch"] / count:.0%}')
    st.caption(f'평가 {count}건 기준 · {FIT_LABELS["partial"]} {ratings["partial"]}건. '
               '고객이 결과를 보고 남긴 평가예요.')

    totals = Counter()
    for (actual, preferred), number in directions.items():
        totals[tuple(sorted((actual, preferred)))] += number
    if not totals:
        st.caption('아직 다른 유형을 선택한 평가가 없어요.')
        return
    st.caption('다른 유형을 선택한 응답을 합계가 높은 순으로 보여줘요. 화살표는 \'테스트 결과 → 고객이 더 맞다고 고른 유형\' 방향이에요.')
    st.table([
        {'유형 A': CHARACTERS[a]['name'], '유형 B': CHARACTERS[b]['name'],
         'A → B': directions[a, b], 'B → A': directions[b, a], '합계': total}
        for (a, b), total in sorted(totals.items(), key=lambda item: (-item[1], item[0]))
    ])


def render_operator_overview(products, demand, brand_id, use_demo):
    listings = {p['product_id']: p for p in available(products)}.values()
    supply = Counter(p['main_code'] for p in listings)
    categories = Counter(p['category'] for p in listings)
    completed = sum(demand.values())
    response_label = '가상 응답' if use_demo else '완료 응답'
    st.subheader(f'{BRANDS[brand_id]["name"]} 총평' if brand_id else '플랫폼 총평')
    st.caption('수집 카탈로그 전체 기준 · 계절과 예산 적용 전 · 품절 표시 상품 제외 · 상품당 대표 추구미 1개')
    stock_col, demand_col, category_col = st.columns(3)

    def list_items(counts, unit, total=None):
        return ''.join(
            f'<li><span>{escape(CHARACTERS[code]["name"])}</span>'
            f'<strong>{count}{unit}{f" · {count / total:.0%}" if total else ""}</strong></li>'
            for code, count in counts.most_common(3) if code in CHARACTERS
        )

    supply_html = f'<ul>{list_items(supply, "개")}</ul>' if supply else '<p>연결된 수집 상품이 없어요.</p>'
    demand_html = (f'<ul>{list_items(demand, "건", completed)}</ul>' if completed
                   else '<p>완료 응답이 아직 없어요. 상품 구성부터 확인할 수 있어요.</p>')
    ordered_categories = sorted(OVERVIEW_CATEGORIES, key=lambda category: -categories[category])
    category_html = ''.join(f'<li><span>{category}</span><strong>{categories[category]}개</strong></li>'
                            for category in ordered_categories)
    stock_col.html(f'<article class="insight-summary"><h3>상품이 많은 추구미</h3><p>수집 상품 {len(listings)}개</p>{supply_html}</article>')
    demand_col.html(f'<article class="insight-summary"><h3>고객에게 많이 나온 추구미</h3><p>{response_label} {completed}건</p>{demand_html}</article>')
    category_col.html(f'<article class="insight-summary"><h3>카테고리 구성</h3><ul class="category-counts">{category_html}</ul></article>')

    with st.expander('9개 유형 전체 비교'):
        rows = []
        for code in sorted(CHARACTERS, key=lambda code: (-demand[code], -supply[code])):
            sample = f'{demand[code]}건 · {demand[code] / completed:.0%}' if completed else '—'
            rows.append(f'<tr><th scope="row">{escape(CHARACTERS[code]["name"])}</th>'
                        f'<td>{supply[code]}개</td><td>{sample}</td></tr>')
        st.html('<table class="insight-table" aria-label="전체 카탈로그와 고객 응답 비교">'
                '<thead><tr><th scope="col">추구미</th><th scope="col">대표 상품</th>'
                f'<th scope="col">{response_label}</th></tr></thead><tbody>{"".join(rows)}</tbody></table>')


def render_brand_priorities(coverage, demand, completed, use_demo):
    st.subheader('보강 우선순위')
    gaps = []
    for code, (counts, candidates) in coverage.items():
        missing = [category for category in CATEGORIES if not counts[category]]
        if missing and (demand[code] or any(p['category'] in CATEGORIES for p in candidates)):
            gaps.append((code, missing))
    gaps.sort(key=lambda row: (-demand[row[0]], -len(row[1])))
    if not gaps:
        st.info('현재 기준에서 보강할 상품군이 없어요.')
        return
    for rank, ((code, missing), column) in enumerate(zip(gaps, st.columns(min(3, len(gaps)))), 1):
        candidates = coverage[code][1]
        reasons = []
        for category in missing:
            prices = [p['price'] for p in candidates if p['category'] == category]
            detail = '가격대를 넓히면 후보 있음' if prices else '이 분위기의 상품 없음 · 후보 찾기'
            reasons.append(f'<li><strong>{category}</strong> {detail}</li>')
        label = '가상 응답' if use_demo else '완료 응답'
        evidence = f'{label} {demand[code]} / {completed}건' if completed else '카탈로그 기준'
        priority = f'{rank}순위' if demand[code] else '상품군 점검'
        column.html(f'<article class="insight-priority"><p>{priority} · {evidence}</p>'
                    f'<h3>{escape(CHARACTERS[code]["name"])}</h3><ul>{"".join(reasons)}</ul></article>')
    if len(gaps) > 3:
        with st.expander('다른 보강 후보 보기'):
            for code, missing in gaps[3:]:
                st.markdown(f'**{CHARACTERS[code]["name"]}** · {" · ".join(missing)} 비어 있음')


def lowest_brand_prices(products):
    prices = {}
    for p in sorted(products, key=lambda item: item['price']):
        prices.setdefault(p['brand_id'], p['price'])
    return ' · '.join(f'{BRANDS[brand]["name"]} {price:,}원부터' for brand, price in list(prices.items())[:3])


def render_platform_gaps(coverage, other_coverage, budgets, demand, use_demo):
    st.subheader('부족한 상품군과 보완 브랜드')
    st.caption('참여 브랜드에 예산 내 후보가 없거나 한 브랜드에 집중된 상품군이에요. 응답이 많은 스타일을 먼저 보여줘요.')
    rows = []
    for code, (_, candidates) in coverage.items():
        for category in CATEGORIES:
            budget = budgets[category]
            matching = [p for p in candidates if p['category'] == category]
            in_budget = [p for p in matching if p['price'] <= budget]
            if len({p['brand_id'] for p in in_budget}) > 1:
                continue
            outside = [p for p in other_coverage[code][1] if p['category'] == category and p['price'] <= budget]
            rows.append((code, category, in_budget, outside, [p for p in matching if p['price'] > budget]))
    if not rows:
        st.info('현재 조건에서 모든 상품군에 두 곳 이상의 참여 브랜드 후보가 있어요.')
        return
    lines = []
    for code, category, candidates, outside, higher in sorted(rows, key=lambda row: (-demand[row[0]], bool(row[2]))):
        if candidates:
            status = '한 브랜드에 집중'
            evidence = lowest_brand_prices(candidates)
            action = f'미참여 보완 후보 · {lowest_brand_prices(outside)}' if outside else '현재 브랜드 상품으로 기획전 구성 검토'
        elif outside:
            status = '예산 내 후보 0개'
            evidence = f'미참여 · {lowest_brand_prices(outside)}'
            action = '현재 미참여 브랜드의 입점 검토'
        elif higher:
            status = '예산 내 후보 0개'
            evidence = f'예산 초과 · {lowest_brand_prices(higher)}'
            action = '낮은 가격대 상품 발굴 또는 예산 조정 검토'
        else:
            status = '연결 후보 0개'
            evidence = '수집 상품에서 확인된 브랜드 없음'
            action = '신규 상품군·브랜드 발굴'
        label = '가상 응답' if use_demo else '완료 응답'
        sample = f'{label} {demand[code]}건' if demand else '카탈로그 기준'
        lines.append(f'<tr><th scope="row">{escape(CHARACTERS[code]["name"])} · {category}'
                     f'<small>{sample}</small></th><td>{status}</td>'
                     f'<td><strong>{escape(evidence)}</strong><small>{escape(action)}</small></td></tr>')
    st.html('<table class="insight-table insight-platform" aria-label="부족한 상품군과 보완 브랜드">'
            '<thead><tr><th scope="col">스타일 · 상품군</th><th scope="col">참여 브랜드 현황</th>'
            '<th scope="col">보완 브랜드와 다음 조치</th></tr></thead>'
            f'<tbody>{"".join(lines)}</tbody></table>')


def render_operator_insights(catalog, responses, active_brand, participants, mode, return_scope=None,
                             *, brand_restriction=None, presentation=False,
                             reaction_events=(), demo_reaction_audience=(), test_starts=(), platform_brands=(),
                             platform_restricted=False):
    st.title('운영자 인사이트')
    if platform_restricted:
        st.caption('열람 범위 · 제휴 플랫폼 테스트와 참여 브랜드')
    elif brand_restriction or not presentation:
        scope_label = f'{BRANDS[brand_restriction]["name"]} 브랜드 담당자' if brand_restriction else 'ch9.me 전체 운영자'
        st.caption(f'열람 범위 · {scope_label}')
    if brand_restriction:
        catalog = [p for p in catalog if p['brand_id'] == brand_restriction]
    elif platform_restricted:
        catalog = [p for p in catalog if p['brand_id'] in platform_brands]
        reaction_events = [e for e in reaction_events if e.get('brand_id') in platform_brands]
        demo_reaction_audience = demo_platform_records(demo_reaction_audience, platform_brands)
        test_starts = demo_platform_records(test_starts, platform_brands)
    st.caption('상품 구성과 고객 추구미를 비교해 어떤 상품군을 더 채울지 확인해요.')
    brands = sorted(BRANDS, key=lambda brand: BRANDS[brand]['name'].casefold())
    season, season_label = current_season()
    initial_budgets = {'상의': '5만 원 이하', '하의': '5만 원 이하',
                       '아우터': '10만 원 이하' if season == 'winter' else '5만 원 이하'}
    default_brand = brand_restriction or PLATFORM_SCOPE
    default_audience = 'storefront' if brand_restriction else 'direct'
    if presentation and not brand_restriction:
        default_brand = (active_brand if mode == 'storefront' else PLATFORM_SCOPE) if test_starts else 'sculptor'
        default_audience = mode if test_starts else 'storefront'
    if platform_restricted:
        default_brand, default_audience = PLATFORM_SCOPE, 'platform'
    default_brand, default_audience, default_budgets, default_demo, default_age = return_scope or (
        default_brand, default_audience, initial_budgets, None, None)
    if platform_restricted:
        brands = [brand for brand in brands if brand in platform_brands]
    choices = [brand_restriction] if brand_restriction else [PLATFORM_SCOPE, *brands]
    scope_column, audience_column = st.columns([1, 1.3])
    selected = scope_column.selectbox(
        '분석할 브랜드', choices, index=choices.index(default_brand) if default_brand in choices else 0,
        format_func=lambda brand: ('참여 브랜드 전체' if platform_restricted else '전체 브랜드')
        if brand == PLATFORM_SCOPE else BRANDS[brand]['name'],
        key='insight_brand', disabled=bool(brand_restriction),
    )
    brand_id = None if selected == PLATFORM_SCOPE else selected
    records = demo_reaction_audience if presentation else responses
    recorded_responses = list(audience_responses(records, None, None))
    platform_records = (test_starts, recorded_responses)
    sources = ['platform'] if platform_restricted else ['direct', 'storefront']
    if not platform_restricted and (not brand_id or brand_id in platform_brands or any(
        matches_test_channel(row, brand_id, 'platform')
        for records in platform_records for row in records
    )):
        sources.append('platform')
    audience_mode = audience_column.radio(
        '고객이 테스트한 곳', sources,
        index=sources.index(default_audience) if default_audience in sources else 0,
        format_func=CHANNEL_LABELS.__getitem__, horizontal=True, key='insight_audience', disabled=platform_restricted,
    )
    source_notes = {
        'direct': 'ch9.me 일반 링크에서 시작한 테스트예요.',
        'storefront': '브랜드 자사몰에 연결한 전용 테스트예요.',
        'platform': '제휴 플랫폼에 연결한 전용 테스트예요.',
    }
    audience_column.caption(source_notes[audience_mode])
    if not presentation:
        audience_column.caption('유입 채널을 기록하기 전에 쌓인 응답은 세 채널의 숫자에 포함되지 않아요.')
    funnel_completions = list(audience_responses(recorded_responses, brand_id, audience_mode))
    scoped_responses = funnel_completions
    with st.container(key='insight-test-flow', border=presentation):
        render_test_funnel(test_starts, funnel_completions, reaction_events, brand_id, audience_mode, presentation)
        if not platform_restricted:
            render_channel_comparison(test_starts, recorded_responses, reaction_events, brand_id, sources)
    use_demo = False
    restore_demo = default_demo if brand_id == default_brand else None
    platform_demo = not brand_id and audience_mode == 'platform' and bool(platform_brands)
    if presentation and ((brand_id == 'sculptor' and audience_mode == 'storefront') or platform_demo):
        st.subheader('가상 응답으로 보는 고객 성향')
        st.caption('미리 만든 응답으로 고객 취향 분포를 살펴볼 수 있어요. 위 숫자에는 이 가상 응답이 집계되지 않아요.')
    if presentation and brand_id == 'sculptor' and audience_mode == 'storefront':
        use_demo = st.toggle('스컬프터 가상 응답 보기', value=True if restore_demo is None else restore_demo,
                             key='insight_sculptor_demo')
    elif presentation and platform_demo:
        use_demo = st.toggle('플랫폼 가상 응답 보기', value=True if restore_demo is None else restore_demo,
                             key='insight_platform_demo')
    if use_demo:
        scoped_responses = demo_responses(brand_id)
    age_band = None
    if scoped_responses or not presentation:
        age_groups = age_style_counts(scoped_responses)
        age_options = ('전체', *age_groups)
        age_column, coverage_column = st.columns([1, 1.3])
        selection = age_column.selectbox(
            '고객 나이대', age_options, index=age_options.index(default_age) if default_age in age_groups else 0,
            format_func=age_band_label,
            key='insight_age_band',
        )
        answered = sum(group.total() for group in age_groups.values())
        coverage_note = '가상 나이대 응답' if use_demo else '나이대 응답'
        coverage_column.caption(f'{coverage_note} {answered} / {len(scoped_responses)}건 · 전체에는 나이대 미응답도 포함돼요.')
        if selection in age_groups:
            age_band = selection
            scoped_responses = [row for row in scoped_responses if row.get('age_band') == age_band]
    demand = Counter(row['code'] for row in scoped_responses)
    completed = sum(demand.values())
    allowed = ({brand_id} if brand_id else
               set(platform_brands) if audience_mode == 'platform' else set(participants))
    scoped_catalog = [p for p in catalog if p['brand_id'] in allowed]
    if use_demo:
        st.info(f'가상 응답 {completed}건을 표시 중이에요. 상품 구성은 수집 카탈로그 기준이에요.')
    elif not presentation and 0 < completed < 100:
        st.caption(f'이 기기에 저장된 완료 응답 {completed}건으로 본 참고용 분포예요. 입고 결정 전에 응답을 더 확인하세요.')
    render_operator_overview(scoped_catalog, demand, brand_id, use_demo)
    if scoped_responses or not presentation or use_demo:
        render_age_breakdown(age_groups, use_demo)

    st.divider()
    reaction_audience = [row for row in funnel_completions if age_band is None or row.get('age_band') == age_band]
    render_recommendation_activity(reaction_events, reaction_audience, catalog, brand_id, audience_mode, presentation)
    st.divider()
    st.subheader('고객이 원하는 분위기 안에서 비어 있는 옷')
    st.caption(f'고객이 많이 고른 분위기부터, 그 안에 어떤 종류의 옷이 비어 있는지 보여줘요. 지금 계절 · {season_label}'
               + (' · 가상 응답 기준' if use_demo else ''))
    with st.expander('가격대 기준 (참고용)'):
        budget_labels = {
            category: column.selectbox(f'{category} 예산', list(BUDGETS),
                                       index=list(BUDGETS).index(default_budgets[category]),
                                       key=f'insight_budget_{category}')
            for category, column in zip(CATEGORIES, st.columns(3))
        }
    budgets = {category: BUDGETS[label] for category, label in budget_labels.items()}
    in_season = seasonal_products(catalog, season)
    products = seasonal_products(scoped_catalog, season)
    coverage = catalog_coverage(products, budgets)
    styles_in_budget = sum(
        any(counts[category] for category in CATEGORIES) for counts, _ in coverage.values()
    )

    if brand_id:
        render_brand_priorities(coverage, demand, completed, use_demo)

    count_col, styles_col = st.columns(2)
    count_col.metric('이번 계절에 추천할 수 있는 상의·하의·아우터', f'{len(available_in_budgets(products, budgets))}개')
    styles_col.metric('추천 후보가 한 개 이상 있는 유형', f'{styles_in_budget} / {len(CHARACTERS)}')
    if not brand_id:
        outside = catalog_coverage([p for p in in_season if p['brand_id'] not in allowed], budgets)
        render_platform_gaps(coverage, outside, budgets, demand, use_demo)
    st.subheader('스타일별 테스트 결과와 추천 가능 상품')
    response_label = '가상 응답' if use_demo else '완료 응답'
    st.caption(f'테스트 분포는 {response_label}의 대표 스타일 기준이에요. 예산은 상품 수에만 적용해요.')
    st.caption('상품은 대표·보조 태그와 수집 당시 가격 기준이에요. 품절로 표시된 상품은 빼고 세요. 한 상품이 여러 스타일에 함께 들어갈 수 있어요.')
    rows = []
    for code in sorted(coverage, key=lambda code: -demand[code]):
        counts, _ = coverage[code]
        cells = ''.join(
            f'<td class="{"insight-present" if counts[c] else "insight-empty"}">{counts[c]}</td>'
            for c in CATEGORIES
        )
        share = f'<small>{demand[code] / completed:.0%}</small>' if completed else ''
        count = str(demand[code]) if completed else '—'
        rows.append(f'<tr><th scope="row">{escape(CHARACTERS[code]["name"])}</th>'
                    f'<td class="insight-demand">{count}{share}</td>{cells}</tr>')
    headings = ''.join(f'<th scope="col">{c}</th>' for c in CATEGORIES)
    st.html('<table class="insight-table" aria-label="스타일별 완료 응답과 추천 가능 상품 수">'
            f'<thead><tr><th scope="col">스타일</th><th scope="col">응답</th>{headings}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table>')

    if not presentation:
        render_result_feedback_insights(scoped_responses)

    return brand_id, audience_mode, budget_labels, use_demo, age_band
