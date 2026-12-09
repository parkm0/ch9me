"""The result feedback vocabulary and display."""
import streamlit as st

from recommender import CHARACTERS
from response_store import update_result

FIT_LABELS = {
    'match': '잘 맞아요',
    'partial': '어느 정도 맞아요',
    'mismatch': '잘 안 맞아요',
}


def render_result_feedback(path, result, row_index, saved):
    code = result['code']
    response_id = result.get('response_id')
    key = response_id or f'legacy-{row_index}'
    saved_fit = saved.get('result_fit')
    saved_style = saved.get('preferred_style')
    with st.container(key='result-feedback', border=True):
        rating = st.pills(
            '내 추구미랑 얼마나 잘 맞아요?', list(FIT_LABELS),
            default=saved_fit if saved_fit in FIT_LABELS else None,
            format_func=FIT_LABELS.__getitem__, key=f'result_fit_{key}',
        )
        preferred = None
        if rating == 'mismatch':
            options = [None, *(other for other in CHARACTERS if other != code)]
            preferred = st.selectbox(
                '더 끌리는 유형이 있어요?', options,
                index=options.index(saved_style) if saved_style in options else 0,
                format_func=lambda value: CHARACTERS[value]['name'] if value else '아직 모르겠어요',
                key=f'preferred_style_{key}',
            )
        unchanged = rating == saved_fit and (preferred or '') == (saved_style if isinstance(saved_style, str) else '')
        if st.button('의견 저장', disabled=rating is None or unchanged, key=f'save_feedback_{key}'):
            if update_result(path, response_id, row_index, code,
                             {'result_fit': rating, 'preferred_style': preferred or ''}):
                st.rerun()
            st.error('의견을 저장하지 못했어요. 잠시 후 다시 시도해 주세요.')
        if saved_fit in FIT_LABELS:
            st.caption('의견을 저장했어요. 다시 선택하면 저장한 의견을 바꿀 수 있어요.')
