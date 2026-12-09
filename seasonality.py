"""Editorial wearability windows used by results in Korea."""
from datetime import datetime, timedelta, timezone

KOREA = timezone(timedelta(hours=9))

BY_MONTH = {
    1: ('winter', '겨울'), 2: ('winter', '겨울'), 3: ('cool', '초봄'),
    4: ('mild', '봄'), 5: ('warm', '늦봄'), 6: ('summer', '여름'),
    7: ('summer', '여름'), 8: ('summer', '여름'), 9: ('warm', '초가을'),
    10: ('mild', '가을'), 11: ('cool', '늦가을'), 12: ('winter', '겨울'),
}


def current_season():
    return BY_MONTH[datetime.now(KOREA).month]


def seasonal_products(records, season):
    """Only admit items explicitly tagged as wearable in this window."""
    return [p for p in records if season in (p.get('season_tags') or ())]
