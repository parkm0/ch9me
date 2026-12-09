"""Local completion and feedback persistence for concurrent Streamlit sessions."""
from tempfile import NamedTemporaryFile
from threading import Lock
from pathlib import Path

import pandas as pd

RESPONSE_LOCK = Lock()
AGE_BANDS = ('10대', '20~24세', '25~29세', '30~34세', '35~39세', '40대', '50대 이상')


def _read(path):
    if path.exists():
        return pd.read_csv(path, encoding='utf-8-sig')
    return pd.DataFrame(columns=['created', 'source', 'code', 'sub', 'situation', 'budget', 'tried', 'purchased'])


def read_responses(path):
    with RESPONSE_LOCK:
        return _read(path)


def _write(path, data):
    with NamedTemporaryFile(dir=path.parent, suffix='.tmp', delete=False) as temp:
        temp_path = Path(temp.name)
    try:
        data.to_csv(temp_path, index=False, encoding='utf-8-sig')
        temp_path.replace(path)
    finally:
        temp_path.unlink(missing_ok=True)


def append_response(path, row):
    with RESPONSE_LOCK:
        data = _read(path)
        _write(path, pd.concat([data, pd.DataFrame([row])], ignore_index=True))
        return len(data)


def result_row(data, response_id, row_index, code):
    if response_id:
        if 'response_id' not in data:
            return None
        matches = data.index[data['response_id'] == response_id]
        row_index = matches[0] if len(matches) == 1 else None
    if row_index is None or row_index not in data.index:
        return None
    row = data.loc[row_index]
    if row['source'] == '실제' and row['code'] == code:
        return row
    return None


def update_result(path, response_id, row_index, code, changes):
    with RESPONSE_LOCK:
        data = _read(path)
        row = result_row(data, response_id, row_index, code)
        if row is None:
            return False
        for key, value in changes.items():
            if key in data:
                data[key] = data[key].astype(object)
            else:
                data[key] = pd.Series(index=data.index, dtype=object)
            data.at[row.name, key] = value
        _write(path, data)
        return True
