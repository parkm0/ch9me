"""Curated, dated product facts and separate editorial style assignments."""
import json
from pathlib import Path
import pandas as pd

CATALOG_PATH=Path(__file__).parent/'data/style-catalog.json'
def catalog_data():
    return json.loads(CATALOG_PATH.read_text(encoding='utf-8'))
_catalog=catalog_data()
BRANDS=_catalog['brands']
STYLE_BRANDS=_catalog['styles']
def load_real_products():
    # Object dtype preserves unknown values instead of converting them to NaN.
    return pd.DataFrame(catalog_data()['products'],dtype=object)
