"""ch9.me: 독립된 9개 스타일에 대한 편집 규칙 기반 진단. 성격·체형 판정이 아닙니다."""
from __future__ import annotations

from math import sqrt
from statistics import mean, pvariance

TAXONOMY_VERSION = "nine-styles-v2"
DIAGNOSIS_VERSION = 8
CHARACTERS = {'SR': {'no': 1, 'name': '내추럴 캐주얼', 'en': 'Natural Casual', 'tag': '#여유', 'color': '#71816a', 'desc': '편안하고 자연스러운 멋을 입고 싶을 때. 부드러운 질감과 여유 있는 핏에 가볍게 겹쳐 입는 레이어링을 더해요.', 'items': '여유 있는 니트, 코튼 셔츠, 스트레이트 데님, 캔버스화', 'ref': '편안한 핏과 자연스러운 질감이 중심이에요.', 'styling_tip': '옷장에 있는 옷 중 몸에 살짝 여유가 있는 것부터 골라보세요. 소매를 한 번 접거나 상의 앞단만 넣으면 편안한 핏이 정돈돼요.'}, 'NR': {'no': 2, 'name': '클린 미니멀', 'en': 'Clean Minimal', 'tag': '#간결', 'color': '#647580', 'desc': '군더더기 없이 단순한 옷차림. 장식을 덜어낸 디자인에 선과 비율, 소재의 대비로 감각을 더해요.', 'items': '간결한 톱, 와이드 슬랙스, 직선적인 재킷, 미니멀 숄더백', 'ref': '간결한 선과 정돈된 비율이 중심이에요.', 'styling_tip': '비슷한 밝기의 무지 옷 두 벌을 골라보세요. 상의 끝과 허리선이 겹치지 않게 길이를 다듬으면 간결한 코디에도 비율이 살아나요.'}, 'NC': {'no': 3, 'name': '클래식 테일러드', 'en': 'Classic Tailored', 'tag': '#정돈', 'color': '#334362', 'desc': '단정하고 믿음직한 인상을 주는 스타일. 구조감 있는 재킷과 셔츠, 반듯한 하의로 오래 입을 수 있는 차림을 완성해요.', 'items': '블레이저, 셔츠, 슬랙스, 미디스커트', 'ref': '어깨선이 잡힌 재킷과 셔츠처럼 반듯한 옷이 중심이에요.', 'styling_tip': '거울에서 어깨선이 제자리에 오는지, 밑단이 한쪽으로 뜨지 않는지 체크해 보세요. 옷의 선이 반듯하면 기본템만으로도 단정해 보여요.'}, 'SC': {'no': 4, 'name': '소프트 프레피', 'en': 'Soft Preppy', 'tag': '#단정발랄', 'color': '#8c775f', 'desc': '밝고 부드러운 톤의 케이블 카디건이나 배색 니트 베스트에 차분한 색감의 짧은 울 쇼츠. 단정한 프레피 룩을 가볍고 발랄하게 입어요.', 'items': '케이블 카디건, 배색 니트 베스트, 울 쇼츠, 로퍼', 'ref': '칼라·니트 베스트·로퍼 같은 스쿨룩 요소가 두드러지고 클래식보다 경쾌해요.', 'styling_tip': '평소 입는 옷에 배색 칼라, 잔줄무늬, 양말처럼 가볍게 눈에 띄는 요소를 하나 더해보세요. 배색 한 가지를 다른 곳에 작게 반복하면 잘 이어져요.'}, 'SE': {'no': 5, 'name': '로맨틱 드리미', 'en': 'Romantic Dreamy', 'tag': '#하늘하늘', 'color': '#a888a2', 'desc': '랩 카디건이나 시어 볼레로처럼 밝고 부드러운 색감의 겉옷에 레이스 밑단 스커트를 더하면 가볍고 사랑스러운 분위기가 나요.', 'items': '랩 카디건, 시어 볼레로, 레이스 미디스커트, 리본 플랫, 레이스 슈슈', 'ref': '얇은 니트와 시어 소재, 레이스 가장자리처럼 가까이에서 보이는 디테일이 이 룩의 포인트예요.', 'styling_tip': '밝고 부드러운 색감에 움직일 때 하늘하늘한 소재를 더해보세요. 평소 입는 옷에도 레이스 끝단이나 작은 리본 하나면 이 무드가 살아나요.'}, 'BE': {'no': 6, 'name': '모던 페미닌', 'en': 'Modern Feminine', 'tag': '#우아', 'color': '#9a6572', 'desc': '우아하면서 자신감 있는 분위기를 원할 때. 드레이프와 허리선, 부드럽게 떨어지는 소재로 몸의 곡선이 드러나는 실루엣을 살려요.', 'items': '드레이프 톱, 곡선적인 미디스커트, 허리선 원피스, 슬링백', 'ref': '허리선과 부드럽게 떨어지는 주름이 포인트예요. 몸에 꼭 붙는 옷이 아니어도 괜찮아요.', 'styling_tip': '옷을 입은 뒤 목선·어깨선·허리선 중 한 곳만 포인트로 잡아보세요. 그 주변에 자연스럽게 생기는 곡선이나 주름을 살리면 기본 옷으로도 분위기가 나요.'}, 'BR': {'no': 7, 'name': '스트릿 엣지', 'en': 'Street Edge', 'tag': '#대담', 'color': '#373c42', 'desc': '비율을 과감하게 바꿔 입는 스타일. 그래픽과 레이어링, 볼륨 있는 아이템으로 자기만의 포인트를 만들어요.', 'items': '그래픽 톱, 와이드 데님, 레더 재킷, 볼륨 있는 신발', 'ref': '과감한 비율과 눈에 띄는 스타일링 포인트가 중심이에요.', 'styling_tip': '평소 코디에서 변화가 가장 쉬운 한 곳을 골라보세요. 상의 길이, 바지 폭, 신발 밑창 중 하나만 과감하게 바꿔도 스타일이 확 달라져요.'}, 'NE': {'no': 8, 'name': '스포티 액티브', 'en': 'Sporty Active', 'tag': '#경쾌', 'color': '#576e6c', 'desc': '활동적이고 가벼운 옷차림을 원할 때. 스포츠에서 온 형태와 기능적인 디테일을 일상에 가볍게 섞어요.', 'items': '트랙재킷, 조거팬츠, 윈드브레이커, 러닝화', 'ref': '트랙재킷·바람막이처럼 운동복에서 온 옷이 중심이에요.', 'styling_tip': '편하게 움직일 수 있는 기본 옷에 배색 줄이나 지퍼 같은 기능성 디테일을 하나 더해보세요. 그 디테일의 색을 양말이나 가방에 살짝 반복하면 자연스럽게 이어져요.'}, 'BC': {'no': 9, 'name': '빈티지 믹스', 'en': 'Vintage Mix', 'tag': '#레트로', 'color': '#a26b46', 'desc': '밝은 톤의 잔줄 셔츠에 따뜻한 색감의 카디건과 체크 스커트를 섞어 빈티지 특유의 색과 패턴을 살려요.', 'items': '잔줄 셔츠, 니트 카디건, 체크 스커트, 골지 롱삭스, T스트랩 슈즈', 'ref': '옛날 느낌이 나는 색과 패턴을 지금 옷과 섞어 입는 스타일이에요. 꼭 구제 옷일 필요는 없어요.', 'styling_tip': '워싱이나 잔체크처럼 오래된 느낌이 나는 요소를 하나 골라보세요. 그 안의 색 하나를 지금 즐겨 입는 무지 옷에 이어주면 자연스럽게 섞여요.'}}
CODES = list(CHARACTERS)
OUTERWEAR_QUESTION = {
    'id': 'Q4',
    'en': 'PICK YOUR OUTER',
    'text': '날이 쌀쌀해지면 가장 자주 손이 갈 아우터는?',
    'options': [
        {'value': 'coat', 'label': '하이넥 울 하프코트', 'tag': 'clean lines',
         'visual': [('coat', '#A69A8B', '')],
         'scores': {'NC': 3, 'NR': 2, 'SC': 2, 'BE': 2}},
        {'value': 'puffer', 'label': '후드 바람막이', 'tag': 'light layers',
         'visual': [('jacket', '#A59989', '')],
         'scores': {'NE': 3, 'SR': 2, 'NR': 1, 'BR': 1}},
        {'value': 'blouson', 'label': '퍼 칼라 스웨이드 블루종', 'tag': 'retro texture',
         'visual': [('jacket', '#947C67', '')],
         'scores': {'BC': 3, 'BR': 2}},
    ],
}
RESULT_HASHTAGS = {
    'SR': ('편안함', '자연스러움', '여유', '무심한멋'),
    'NR': ('깔끔함', '담백함', '무심함', '간결함'),
    'NC': ('단정함', '정돈된실루엣', '클래식', '차분함'),
    'SC': ('경쾌함', '단정발랄', '컬리지무드', '가벼운장난기'),
    'SE': ('사랑스러움', '부드러움', '서정적', '가벼운설렘'),
    'BE': ('우아함', '자신감', '흐르는실루엣', '절제된페미닌'),
    'BR': ('대담함', '시크함', '자유로움', '볼드한레이어링'),
    'NE': ('활동적', '경쾌함', '가벼움', '스포티'),
    'BC': ('복고감성', '따뜻함', '패턴믹스', '취향이보이는룩'),
}
QUESTIONS = [{'id': 'Q1', 'en': 'PICK YOUR TEXTURE', 'text': '지금 가장 입고 싶은 소재는?', 'options': [{'value': 'S', 'label': '보들보들 니트, 시폰', 'tag': 'soft & cozy', 'visual': [('knit', '#EFE4D2', 'knit'), ('blouse', '#F2C9D0', '')], 'scores': {'SR': 3, 'SC': 3, 'SE': 2, 'BE': 1, 'BC': 1}}, {'value': 'N', 'label': '빳빳한 코튼, 울', 'tag': 'crisp & clean', 'visual': [('shirt', '#FFFFFF', ''), ('slacks', '#2E3A59', '')], 'scores': {'NR': 3, 'NC': 3, 'SC': 2, 'SR': 1, 'NE': 1}}, {'value': 'B', 'label': '반짝이는 새틴, 레더', 'tag': 'shine & bold', 'visual': [('miniskirt', '#B3263A', 'shine'), ('jacket', '#1E1E22', 'shine')], 'scores': {'BR': 3, 'BE': 2, 'BC': 1}}]}, {
    'id': 'Q2',
    'en': 'PICK YOUR DETAILS',
    'text': '옷에 더하고 싶은 디테일은?',
    'options': [
        {'value': 'S', 'label': '허리에 주름이 잡히는 드레이프', 'tag': 'soft drape',
         'scores': {'BE': 3, 'SE': 1}},
        {'value': 'N', 'label': '셔츠 위에 니트 겹쳐 입기', 'tag': 'clean layers',
         'scores': {'NR': 3, 'NC': 2, 'SR': 2, 'SC': 3, 'NE': 1}},
        {'value': 'B', 'label': '투웨이 지퍼와 절개', 'tag': 'zip detail',
         'scores': {'BR': 3, 'NE': 3}},
        {'value': 'L', 'label': '목둘레에 얇은 레이스 장식', 'tag': 'lace trim',
         'image': 'quiz-lace', 'scores': {'SE': 3, 'SC': 1, 'BC': 1}},
    ],
}, {'id': 'Q3', 'en': 'PICK YOUR SILHOUETTE', 'text': '입어보고 싶은 실루엣은?', 'options': [{'value': 'S', 'label': '몸에 붙지 않고 여유 있게', 'tag': 'flowy', 'visual': [('shirt', '#E9D8C4', ''), ('wide', '#AE9D8A', '')], 'scores': {'SR': 3, 'SE': 1, 'BE': 2, 'BC': 1}}, {'value': 'N', 'label': '어깨와 바짓선이 반듯하게', 'tag': 'tailored', 'visual': [('jacket', '#3B4252', ''), ('straight', '#3B4252', '')], 'scores': {'NC': 3, 'NR': 2, 'SC': 2, 'BE': 1}}, {'value': 'B', 'label': '크롭·미니·오버사이즈로 과감하게', 'tag': 'statement', 'visual': [('crop', '#1E1E22', ''), ('miniskirt', '#C8343E', 'check')], 'scores': {'BR': 3, 'NE': 1, 'BE': 1, 'BC': 1}}]}, OUTERWEAR_QUESTION, {
    'id': 'Q5',
    'en': 'PICK YOUR SHOES',
    'text': '코디에 더하고 싶은 신발은?',
    'options': [
        {'value': 'C', 'label': '페니 로퍼', 'tag': 'penny loafer',
         'image': 'quiz-loafer', 'scores': {'NC': 2, 'SC': 3, 'NR': 2, 'BC': 1}},
        {'value': 'R', 'label': '독일군 스타일 스니커즈', 'tag': 'everyday',
         'scores': {'SR': 3, 'NE': 2, 'NR': 2, 'BR': 1}},
        {'value': 'E', 'label': '부츠, 청키 슈즈', 'tag': 'chunky',
         'scores': {'BR': 3, 'BC': 2, 'BE': 1}},
        {'value': 'M', 'label': '스트랩 메리제인', 'tag': 'mary jane',
         'image': 'quiz-mary-jane', 'scores': {'SE': 3, 'SC': 2, 'BE': 2, 'BC': 2}},
    ],
}, {'id': 'Q6', 'en': 'PICK YOUR BAG', 'text': '들고 싶은 가방은?', 'options': [{'value': 'C', 'label': '각 잡힌 가죽 숄더백', 'tag': 'structured', 'visual': [('shoulderbag', '#E7CFC4', '')], 'scores': {'NC': 3, 'BE': 3, 'NR': 2, 'SC': 2, 'SE': 1}}, {'value': 'R', 'label': '캔버스 토트백', 'tag': 'carry-all', 'visual': [('tote', '#EFE4D2', '')], 'scores': {'SR': 3, 'BC': 1, 'SC': 1, 'SE': 1, 'NR': 1}}, {'value': 'E', 'label': '나일론 슬링 크로스백', 'tag': 'hands-free', 'visual': [('crossbody', '#2B2B2B', '')], 'scores': {'NE': 3, 'BR': 3, 'SR': 1}}]}]
OUTFITS = {'SR': {'label': '여유 있는 니트 + 스트레이트 데님 + 캔버스화', 'tag': 'natural layers', 'visual': []}, 'NR': {'label': '간결한 톱 + 와이드 슬랙스 + 미니멀 숄더백', 'tag': 'clean lines', 'visual': []}, 'NC': {'label': '블레이저 + 셔츠 + 슬랙스', 'tag': 'tailored balance', 'visual': []}, 'SC': {'label': '칼라 니트 + 플리츠스커트 + 로퍼', 'tag': 'soft prep', 'visual': []}, 'SE': {'label': '레이스 블라우스 + 셔링스커트 + 메리제인', 'tag': 'romantic details', 'visual': []}, 'BE': {'label': '흐르는 슬립 원피스 + 간결한 재킷 + 슬링백', 'tag': 'modern curves', 'visual': []}, 'BR': {'label': '오버핏 후디 + 레더 재킷 + 볼륨 있는 신발', 'tag': 'street proportions', 'visual': []}, 'NE': {'label': '스웨트 톱 + 트랙팬츠 + 스포츠 스니커즈', 'tag': 'active rhythm', 'visual': []}, 'BC': {'label': '플로럴 원피스 + 레트로 니트 + 메리제인', 'tag': 'stories in texture', 'visual': []}}
NEIGHBORS = {'SR': ['NR', 'BC', 'NE'], 'NR': ['NC', 'SR', 'BE'], 'NC': ['NR', 'SC', 'BE'], 'SC': ['NC', 'SE', 'BC'], 'SE': ['BE', 'SC', 'BC'], 'BE': ['NR', 'NC', 'SE'], 'BR': ['NE', 'BC'], 'NE': ['BR', 'SR'], 'BC': ['SR', 'SC', 'BR', 'SE']}
STYLE_KEYWORDS = {'SR': ['린넨', '루즈', '캔버스', '코튼 셔츠', '편안', '내추럴', '오버셔츠'], 'NR': ['베이직', '스트레이트', '톤온톤', '미니멀', '무지', '간결'], 'NC': ['테일러드', '트렌치', '슬랙스', '블레이저', '정장', '수트'], 'SC': ['케이블', '플리츠', '카디건', '로퍼', '옥스퍼드', '프레피', '칼라', '럭비'], 'SE': ['시어', '리본', '튤', '발레', '프릴', '레이스', '볼레로', '티어드', '쉬폰', '플로럴'], 'BE': ['드레이프', '셔링', '새틴', '실크', '슬링백', '원숄더', '글리터', '시퀸', '우아'], 'BR': ['그래픽', '스트릿', '펑크', '레더', '카고', '오버핏', '스터드', '버클', '컷아웃'], 'NE': ['트랙', '조거', '윈드브레이커', '바람막이', '러닝', '스포츠', '트레이닝', '레깅스'], 'BC': ['레트로', '빈티지', '체크', '코듀로이', '자카드', '도트', '스웨이드', '워싱']}
SITUATIONS = ["가벼운 외출", "출근", "데이트", "여행"]
BUDGETS = {"5만 원 이하":50000, "10만 원 이하":100000, "12만 원 이하":120000, "20만 원 이하":200000, "상관없음":10**9}
COLORS = ["뉴트럴", "파스텔", "다크", "비비드"]
FITS = ["슬림", "레귤러", "오버"]
WEIGHTS = {"대표 캐릭터":3, "보조 캐릭터":1, "색":1, "핏":1, "상황":1, "예산":1}
FINISH_MAX_BONUS = 1.5
FINISH_CUES = {
    'SR': '몸에 붙지 않는 부드럽고 여유 있는 핏',
    'NR': '장식 없이 길이와 비율만 맞춘 깔끔한 옷',
    'NC': '어깨선과 주름이 반듯하게 잡힌 테일러링',
    'SC': '칼라 셔츠 위에 니트를 겹쳐 입은 경쾌한 차림',
    'SE': '레이스와 잔잔한 주름 장식',
    'BE': '허리나 어깨에 부드럽게 주름이 잡히는 드레이프',
    'BR': '소매나 바지 한 곳에 크게 볼륨을 준 옷',
    'NE': '움직임이 편한 가벼운 소재와 기능성 디테일',
    'BC': '잔체크나 코듀로이처럼 복고 느낌이 나는 질감',
}
FINISH_PAIR_CUES = {
    frozenset(('NR', 'NC')): {'NR': '칼라 없는 간결한 재킷', 'NC': '어깨선이 잡힌 라펠 재킷'},
    frozenset(('NC', 'SC')): {'NC': '셔츠 위에 반듯한 라펠 재킷', 'SC': '셔츠 위에 가볍게 겹친 니트 베스트'},
    frozenset(('NR', 'SC')): {'NR': '티셔츠 위에 매끈한 무지 카디건', 'SC': '칼라 셔츠 위에 케이블 니트 베스트'},
    frozenset(('SE', 'BE')): {'SE': '목둘레에 얇은 레이스', 'BE': '허리에 주름이 잡히는 드레이프'},
    frozenset(('SE', 'BC')): {'SE': '스커트 끝에 은은하게 비치는 레이스', 'BC': '스커트에 드러나는 복고풍 잔체크'},
    frozenset(('BR', 'NE')): {'BR': '한쪽에 볼륨을 준 와이드 카고팬츠', 'NE': '가볍고 편한 트랙팬츠'},
    frozenset(('SR', 'NR')): {'SR': '자연스러운 주름이 남는 여유 있는 셔츠', 'NR': '장식 없이 깔끔한 셔츠'},
    frozenset(('SC', 'BE')): {'SC': '칼라와 배색이 포인트인 니트', 'BE': '허리에 주름이 잡힌 톱'},
    frozenset(('SC', 'BC')): {'SC': '칼라 셔츠 위에 겹쳐 입은 배색 니트', 'BC': '잔체크 셔츠 위에 겹쳐 입은 복고풍 니트'},
}


def label(code):
    c = CHARACTERS[code]
    return f"Ch.{c['no']} {c['name']}"


def _score_reference():
    # Use the expected mean and spread if all options within a question
    # were equally likely. These are scoring references, not survey data.
    stats = {}
    for code in CODES:
        points = [[o['scores'].get(code, 0) for o in q['options']] for q in QUESTIONS]
        stats[code] = (sum(map(mean, points)), sqrt(sum(map(pvariance, points))))
    return stats


SCORE_REFERENCE = _score_reference()


def _base_result(answers):
    raw = dict.fromkeys(CODES, 0)
    evidence = {c: [] for c in CODES}
    for q in QUESTIONS:
        picked = next((o for o in q['options'] if o['value'] == answers.get(q['id'])), None)
        if picked is None:
            raise ValueError(q['id']+"의 응답이 없거나 유효하지 않아요.")
        for code, points in picked['scores'].items():
            raw[code] += points
            evidence[code].append(q['id']+" "+picked['label'])
    scores = {
        code: round(8 + 2.6 * (raw[code] - avg) / spread, 8)
        for code, (avg, spread) in SCORE_REFERENCE.items()
    }
    return scores, evidence


def _finish_options(scores):
    finalists = sorted(CODES, key=lambda code: -scores[code])[:2]
    cues = FINISH_PAIR_CUES.get(frozenset(finalists), FINISH_CUES)
    # Page order is independent of which finalist currently leads.
    return {code: cues[code] for code in CODES if code in finalists}


def finishing_options(answers):
    """Build the last question from the two highest candidates after Q1–Q6."""
    scores, _ = _base_result(answers)
    return _finish_options(scores)


def diagnose(answers):
    """Summarize editorial style preferences from seven questions."""
    base, evidence = _base_result(answers)
    options = _finish_options(base)
    choice = answers.get('Q7')
    if choice != 'skip' and choice not in options:
        raise ValueError("Q7에서 표시된 두 가지 디테일 중 하나를 선택해주세요.")

    scores = base.copy()
    finalist_scores = [base[code] for code in options]
    if choice in options and abs(finalist_scores[0] - finalist_scores[1]) < FINISH_MAX_BONUS:
        scores[choice] += FINISH_MAX_BONUS
        evidence[choice].append('Q7 '+options[choice])
    order = sorted(CODES, key=lambda c: (-scores[c], -base[c]))
    main, second = order[:2]
    sub = second if evidence[second] and scores[main] - scores[second] <= 3 else None
    steps = [
        "Q1~Q6에서 고른 옷의 소재·디테일·실루엣과 소품에 스타일 점수를 더해요.",
        "유형마다 점수가 쌓이는 방식의 차이를 보정한 뒤 가까운 두 후보를 비교해요.",
        "Q7은 앞선 점수가 가까울 때만 대표 유형을 바꿀 수 있어요. 차이가 큰 경우 앞선 결과를 유지해요.",
        "중심 추구미: "+label(main)+" · 편집 점수 "+f"{scores[main]:.2f}",
        "선택 근거: "+(" / ".join(evidence[main]) or "전체 응답을 함께 고려했어요."),
        ("함께 끌린 무드: "+label(sub)) if sub else "상품 추천은 대표 유형을 기준으로 해요.",
        "퍼스널컬러·상황·상품당 예산은 추구미 점수에 반영하지 않아요. 점수는 확률이나 성격 판정이 아니에요.",
    ]
    return dict(code=main, sub=sub, runner_up=second, steps=steps, scores={c: round(scores[c],4) for c in CODES},
                evidence=evidence, diagnosis_version=DIAGNOSIS_VERSION, taxonomy_version=TAXONOMY_VERSION)


def score_product(p,code,sub=None,situation=None,budget=10**9,color=None,fit=None):
    reasons,score=[],0
    if p["main_code"]==code:
        score+=3;reasons.append(CHARACTERS[code]["name"]+" 대표 아이템 +3")
    if (sub and p["main_code"]==sub) or p.get("sub_code")==code:
        score+=1;reasons.append("명시된 보조 스타일과도 연결돼요 +1")
    if color and p.get("color")==color:
        score+=1;reasons.append("원하는 색("+color+") +1")
    if fit and p.get("fit")==fit:
        score+=1;reasons.append("원하는 핏("+fit+") +1")
    if situation:
        # Legacy products use the previous label for the same recommendation use case.
        selected = "가벼운 외출" if situation == "주말" else situation
        tags = str(p.get("situations", "")).replace("주말", "가벼운 외출").split(",")
        if selected in tags:
            score+=1;reasons.append(selected+" 상황 태그 +1")
    if int(p["price"])<=budget:
        score+=1;reasons.append("상품당 예산 안 +1")
    return score,reasons

def recommend(products,code,sub=None,situation=None,budget=10**9,color=None,fit=None,k=4):
    # Compatibility API: same eligibility/review ordering as the commerce screen.
    from commerce import scored
    picked,categories=[],set()
    for item in scored(products,code,sub,situation,budget,color,fit):
        category=item["product"]["category"]
        if category not in categories:
            categories.add(category);picked.append(item)
        if len(picked)>=k:break
    return picked
