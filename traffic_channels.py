"""Entry channels are independent of the recommendation catalogue mode."""

from collections.abc import Mapping
from dataclasses import dataclass

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError


CHANNEL_LABELS = {
    'direct': 'ch9.me 직접 방문',
    'storefront': '브랜드 자사몰',
    'platform': '제휴 플랫폼',
}


@dataclass(frozen=True)
class PartnerEntry:
    channel: str
    brands: tuple[str, ...]


def configured_partner_entries(brand_ids):
    try:
        settings = st.secrets.get('test_entrypoints', {})
    except StreamlitSecretNotFoundError:
        return {}
    if not isinstance(settings, Mapping):
        return {}
    entries = {}
    for slug, spec in settings.items():
        if not isinstance(spec, Mapping):
            continue
        channel = spec.get('channel')
        brand = spec.get('brand')
        if channel == 'storefront' and isinstance(brand, str) and brand in brand_ids:
            entries[slug] = PartnerEntry(channel, (brand,))
        if channel == 'platform':
            brands = spec.get('brands', ())
            if isinstance(brands, (list, tuple)) and brands and all(
                isinstance(brand, str) and brand in brand_ids for brand in brands
            ):
                entries[slug] = PartnerEntry(channel, tuple(dict.fromkeys(brands)))
    return entries


def matches_test_channel(row, brand_id, channel):
    if row.get('entry_channel') != channel:
        return False
    if not brand_id:
        return True
    if channel == 'storefront':
        return row.get('brand_id') == brand_id
    return brand_id in {brand.strip() for brand in str(row.get('participating_brands', '')).split(',')}


def demo_platform_records(records, brands):
    """Keep tests from the demo platform that included a brand in its visible roster."""
    allowed = set(brands)
    return [row for row in records if row.get('entry_channel') == 'platform' and
            allowed.intersection(str(row.get('participating_brands', '')).split(','))]
