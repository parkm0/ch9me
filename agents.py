"""ch9.me AI 에이전트 5개

각 에이전트는 '목표 → 관찰 → 판단 → 행동 → 기록' 순서로 일하고, 무엇을 했는지 log에 남긴다.
기본은 규칙 기반으로 동작하고, OPENAI_API_KEY 환경변수가 있으면 문장 생성에 LLM을 쓴다.
"""
from __future__ import annotations

import json
import os
import re
import requests
from datetime import datetime

import pandas as pd

from recommender import CHARACTERS, CODES, COLORS, FITS, STYLE_KEYWORDS, NEIGHBORS, label, recommend


def josa(word: str, a: str, b: str) -> str:
    """받침이 있으면 a, 없으면 b를 붙인다. 예: josa('클린걸','이었어요','였어요')"""
    ch = word.strip()[-1]
    has = 0xAC00 <= ord(ch) <= 0xD7A3 and (ord(ch) - 0xAC00) % 28 != 0
    return word + (a if has else b)


# ---------------------------------------------------------------------------
# 공통: 활동 기록과 (선택) LLM 호출
# ---------------------------------------------------------------------------
class Agent:
    name = "에이전트"
    goal = ""

    def __init__(self, log: list | None = None):
        self.log = log if log is not None else []

    def note(self, step: str, detail: str):
        self.log.append(dict(time=datetime.now().strftime("%H:%M:%S"), agent=self.name, step=step, detail=detail))


def ask_gpt(question, system="", api_key=None):
    key = api_key or os.environ.get("OPENAI_API_KEY")
    r = requests.post("https://api.openai.com/v1/responses", headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                      json={"model": "gpt-5.4-mini", "instructions": system, "input": question, "reasoning": {"effort": "low"}}, timeout=60)
    if r.status_code != 200: raise RuntimeError(f"OpenAI 오류 {r.status_code}: {r.text[:300]}")
    return "".join(c.get("text", "") for o in r.json().get("output", []) if o.get("type") == "message" for c in o.get("content", []) if c.get("type") == "output_text")

def llm(prompt):
    """기존 선택 기능만 유지. 기본은 규칙 기반이며 네트워크 호출을 하지 않습니다."""
    if os.environ.get("CH9_ENABLE_LLM") != "1" or not os.environ.get("OPENAI_API_KEY"):
        return None
    try:
        return ask_gpt(prompt)
    except Exception:
        return None

# ---------------------------------------------------------------------------
# ① 태깅 에이전트: 새 상품에 캐릭터 코드와 세부 태그를 단다
# ---------------------------------------------------------------------------
KEYWORDS = STYLE_KEYWORDS
COLOR_WORDS = {"뉴트럴": ["베이지", "아이보리", "그레이", "크림", "화이트", "카키", "오트밀"],
               "파스텔": ["파스텔", "라벤더", "민트", "핑크", "스카이", "레몬"],
               "다크": ["블랙", "네이비", "차콜", "브라운", "다크", "버건디"],
               "비비드": ["레드", "옐로", "오렌지", "그린", "비비드", "코발트", "플로럴"]}
FIT_WORDS = {"슬림": ["슬림", "크롭", "타이트", "미니"], "오버": ["오버", "와이드", "루즈", "박시"]}
SIT_WORDS = {"출근": ["오피스", "출근", "셔츠", "슬랙스", "재킷", "블레이저"], "가벼운 외출": ["데님", "후드", "스니커즈", "캐주얼"],
             "데이트": ["원피스", "리본", "새틴", "힐", "레이스"], "여행": ["토트", "크로스", "나일론", "카고", "캔버스"]}
CAT_WORDS = {"아우터": ["재킷", "코트", "카디건", "점퍼", "베스트", "집업", "볼레로", "트렌치"],
             "원피스": ["원피스", "드레스"], "하의": ["팬츠", "스커트", "슬랙스", "데님", "진"],
             "신발": ["슈즈", "부츠", "스니커즈", "로퍼", "힐", "플랫", "샌들"],
             "잡화": ["백", "가방", "캡", "이어링", "헤어", "목걸이", "벨트"]}


class TaggingAgent(Agent):
    name = "① 태깅 에이전트"
    goal = "새 상품에 9개 유형 중 대표·보조 코드와 색·핏·상황 태그를 달아요"

    def run(self, product_name: str, description: str = "", price: int = 0) -> dict:
        text = f"{product_name} {description}"
        self.note("관찰", f"상품명·설명 읽기: '{product_name}'")
        scores = {c: sum(text.count(w) for w in ws) for c, ws in KEYWORDS.items()}
        hits = {c: [w for w in ws if w in text] for c, ws in KEYWORDS.items()}
        ranked = sorted(scores.items(), key=lambda x: -x[1])
        total = sum(scores.values())
        main = ranked[0][0] if total else "NR"
        sub = ranked[1][0] if total and ranked[1][1] > 0 else None
        conf = round(ranked[0][1] / total, 2) if total else 0.0
        self.note("판단", "키워드 점수 " + ", ".join(f"{c}:{s}" for c, s in ranked if s) if total else "맞는 키워드 없음")

        def pick(table, default):
            for k, ws in table.items():
                if any(w in text for w in ws):
                    return k
            return default

        result = dict(main_code=main, sub_code=sub or "", color=pick(COLOR_WORDS, "뉴트럴"), fit=pick(FIT_WORDS, "레귤러"),
                      situations=",".join([s for s, ws in SIT_WORDS.items() if any(w in text for w in ws)] or ["가벼운 외출"]),
                      category=pick(CAT_WORDS, "상의"), confidence=conf,
                      evidence=", ".join(hits[main]) if total else "", source="규칙")

        # 선택: LLM이 있으면 두 번째 의견을 받아 확신도가 낮을 때 대신 쓴다
        if conf < 0.6:
            answer = llm(self._prompt(product_name, description))
            if answer:
                try:
                    j = json.loads(re.search(r"\{.*\}", answer, re.S).group(0))
                    if j.get("main_code") in CODES:
                        result.update(main_code=j["main_code"], sub_code=j.get("sub_code", ""),
                                      confidence=float(j.get("confidence", conf)), source="LLM")
                        self.note("판단", f"규칙 확신도 낮음 → LLM 의견 채택: {j['main_code']}")
                except Exception:
                    pass
        result["needs_review"] = result["confidence"] < 0.5
        self.note("행동", f"{label(result['main_code'])} 제안 (확신도 {result['confidence']:.0%})"
                  + (" → 사람 검토 요청" if result["needs_review"] else " → 자동 승인 가능"))
        return result

    @staticmethod
    def _prompt(name, desc):
        chars = "\n".join(f"{c}: {v['name']} - {v['items']}" for c, v in CHARACTERS.items())
        return (f"패션 상품을 아래 9개 캐릭터 중 하나로 분류해. JSON만 답해: "
                f'{{"main_code":"..","sub_code":"..","confidence":0~1}}\n{chars}\n상품: {name}\n설명: {desc}')


# ---------------------------------------------------------------------------
# ② 추천 에이전트: 손님 결과에 맞는 옷장 4개를 고른다
# ---------------------------------------------------------------------------
class RecommendAgent(Agent):
    name = "② 추천 에이전트"
    goal = "고객의 추구미 유형에 맞는 상품 4개를 고르고 이유를 설명해요"

    def run(self, products: list[dict], code: str, sub: str | None, situation: str | None, budget: int,
           color: str | None = None, fit: str | None = None) -> list[dict]:
        sold_out = sum(1 for p in products if p["main_code"] == code and (bool(p.get("sold_out")) if p.get("is_real") else int(p.get("stock") or 0)<=0))
        self.note("관찰", f"{label(code)} 상품 {sum(p['main_code'] == code for p in products)}개 중 품절 {sold_out}개")
        picks = recommend(products, code, sub, situation, budget, color, fit)
        own = sum(1 for x in picks if x["product"]["main_code"] == code)
        self.note("판단", "점수 = 3·대표 + 1·보조 + 1·색 + 1·핏 + 1·상황 + 1·예산, 같은 카테고리는 1개만")
        if own < len(picks):
            self.note("행동", f"대표 상품이 {own}개뿐이라 보조·비슷한 유형 상품 {len(picks) - own}개로 채움")
        else:
            self.note("행동", f"대표 상품 {own}개로 추천 완료")
        return picks


# ---------------------------------------------------------------------------
# ③ 무드 필름 에이전트: 추천 상품으로 15초 숏폼 콘티를 만든다
# ---------------------------------------------------------------------------
SHOTS = {"S": ("따뜻한 자연광", "천천히 다가가는 클로즈업"), "N": ("깨끗한 화이트 톤", "정면 고정 컷"),
         "B": ("대비 강한 조명", "빠른 컷 전환")}
PLACES = {"C": "오래된 서점", "R": "햇살 드는 카페", "E": "밤의 골목"}


class MoodFilmAgent(Agent):
    name = "③ 무드 필름 에이전트"
    goal = "추천 상품으로 유형 무드에 맞는 15초 숏폼 콘티를 만들어요"

    def run(self, code: str, picks: list[dict]) -> list[dict]:
        c = CHARACTERS[code]
        light, camera, place = {
            "SR":("부드러운 자연광","천천히 움직이는 디테일 컷","햇살이 드는 산책길"),
            "NR":("깨끗한 자연광","간결한 고정 컷","여백이 있는 스튜디오"),
            "NC":("차분한 측면광","선과 핏을 보여주는 컷","정돈된 서점"),
            "SC":("부드러운 자연광","경쾌한 디테일 컷","캠퍼스 산책길"),
            "SE":("확산된 자연광","소재를 따라가는 클로즈업","꽃이 있는 창가"),
            "BE":("은은한 측면광","드레이프를 따라가는 컷","간결한 실내 공간"),
            "BR":("대비감 있는 조명","비율을 보여주는 빠른 컷","도시의 거리"),
            "NE":("밝은 자연광","움직임을 따라가는 컷","공원 산책길"),
            "BC":("따뜻한 자연광","질감을 보여주는 디테일 컷","오래된 레코드 가게")
        }[code]
        names = [x["product"]["name"] for x in picks] + ["", "", ""]
        self.note("관찰", f"{c['name']} 무드: {light}, {place}")
        scenes = [dict(time="0~5초", shot=f"{place}, {light}, {camera}", product=names[0],
                       caption=f"이번 시즌 내 추구미는 {c['name']}"),
                  dict(time="5~10초", shot=f"{josa(names[1], '과', '와')} {names[2]} 코디 디테일 3컷", product=f"{names[1]} · {names[2]}",
                       caption=c["desc"].split(".")[0]),
                  dict(time="10~15초", shot="전신 컷 + 로고", product=names[3] or names[0],
                       caption=f"{c['tag']} · 너의 추구미는? ch9.me")]
        better = llm(f"패션 숏폼 15초 콘티의 자막 3줄을 더 감각적으로 바꿔줘. 줄바꿈으로만 답해.\n"
                     + "\n".join(s["caption"] for s in scenes))
        if better:
            for s, line in zip(scenes, [l for l in better.splitlines() if l.strip()][:3]):
                s["caption"] = line.strip()
        self.note("행동", "3장면 콘티 생성 → 영상 생성 도구로 전달 대기 (사람 승인 후 게시)")
        return scenes


# ---------------------------------------------------------------------------
# ④ 진단 리포트 에이전트: 손님 수요와 상품 공급을 비교해 쇼핑몰을 진단한다
# ---------------------------------------------------------------------------
class ReportAgent(Agent):
    name = "④ 진단 리포트 에이전트"
    goal = "고객 추구미 분포와 상품 구성을 비교해 문제를 찾고 해결책을 제안해요"

    def run(self, products: pd.DataFrame, responses: pd.DataFrame, min_n: int = 100, gap_pt: float = 5.0) -> dict:
        n = len(responses)
        self.note("관찰", f"참여 {n}명, 상품 {len(products)}개 불러옴")
        demand = responses["code"].value_counts().reindex(CODES, fill_value=0)
        supply = products["main_code"].value_counts().reindex(CODES, fill_value=0)
        tried = responses["tried"].fillna("").astype(str).str.split(",").explode().value_counts().reindex(CODES, fill_value=0)
        table = pd.DataFrame({
            "캐릭터": [label(c) for c in CODES],
            "손님 비율(%)": (demand / max(n, 1) * 100).round(1).values,
            "상품 비율(%)": (supply / max(len(products), 1) * 100).round(1).values,
            "구매 전환율": "미측정",
            "다른 추구미 입어보기(회)": tried.values,
        }, index=CODES)
        table["차이(%p)"] = (table["손님 비율(%)"] - table["상품 비율(%)"]).round(1)
        table["진단"] = table["차이(%p)"].apply(lambda g: "공급 부족" if g >= gap_pt else ("공급 과잉" if g <= -gap_pt else "균형"))
        self.note("판단", f"차이가 ±{gap_pt}%p를 넘으면 부족·과잉으로 판정")

        actions = []
        for code, r in table.sort_values("차이(%p)", ascending=False).iterrows():
            c = CHARACTERS[code]
            if r["진단"] == "공급 부족":
                actions.append(dict(캐릭터=label(code), 유형="상품 기획",
                                    제안=f"고객 {r['손님 비율(%)']}% 대비 상품 {r['상품 비율(%)']}%. {c['items'].split(', ')[0]}·"
                                         f"{c['items'].split(', ')[1]}의 상품 구색 보강을 검토하세요."))
            elif r["진단"] == "공급 과잉":
                near = NEIGHBORS[code]
                actions.append(dict(캐릭터=label(code), 유형="재고 정리",
                                    제안=f"상품 비율이 고객 비율보다 {abs(r['차이(%p)'])}%p 높아요. 비슷한 유형({', '.join(near[:2])}) 고객 추천에 "
                                         f"보조 상품으로 노출을 늘리고, 시즌 말 할인을 검토하세요."))
        top = table["손님 비율(%)"].idxmax()
        actions.append(dict(캐릭터=label(top), 유형="마케팅",
                            제안=f"고객에게 가장 많이 나온 유형은 {josa(CHARACTERS[top]['name'], '이에요', '예요')}. 메인 배너와 무드 필름을 이 유형 중심으로 바꿔 보세요."))
        hot = table["다른 추구미 입어보기(회)"].idxmax()
        if table.loc[hot, "다른 추구미 입어보기(회)"] > 0:
            actions.append(dict(캐릭터=label(hot), 유형="다음 시즌",
                                제안=f"고객들이 '다른 추구미 입어보기'에서 {josa(CHARACTERS[hot]['name'], '을', '를')} 가장 많이 골랐어요"
                                     f"({table.loc[hot, '다른 추구미 입어보기(회)']}회). 결과와 달라도 입어보고 싶어 한 유형이니 다음 시즌 테스트 상품으로 넣어 보세요."))
        self.note("행동", f"제안 {len(actions)}개 작성")
        summary = llm("쇼핑몰 사장님에게 3문장으로 이번 달 진단 요약을 써줘.\n" + table.to_csv()) or (
            f"이번 달 참여 고객 {n}명 기준, 공급 부족 유형은 "
            f"{', '.join(CHARACTERS[c]['name'] for c in table.index[table['진단'] == '공급 부족']) or '없음'}, "
            f"공급 과잉 유형은 {josa(', '.join(CHARACTERS[c]['name'] for c in table.index[table['진단'] == '공급 과잉']) or '없음', '이에요', '예요')}.")
        return dict(table=table, actions=pd.DataFrame(actions), summary=summary,
                    reliable=n >= min_n, n=n)


# ---------------------------------------------------------------------------
# ⑤ 시즌 에이전트: 시즌이 바뀌면 재진단 알림을 캐릭터별로 만든다
# ---------------------------------------------------------------------------
NEXT = {"2026 F/W": "2027 S/S"}


class SeasonAgent(Agent):
    name = "⑤ 시즌 에이전트"
    goal = "시즌이 바뀔 때 고객을 다시 불러 추구미를 다시 확인하게 해요"

    def run(self, responses: pd.DataFrame, season: str = "2026 F/W") -> pd.DataFrame:
        nxt = NEXT.get(season, "새 시즌")
        counts = responses["code"].value_counts()
        self.note("관찰", f"{season} 결과 {len(responses)}건, 다음 시즌 {nxt}")
        rows = []
        for code, cnt in counts.items():
            if code not in CHARACTERS:
                continue
            c = CHARACTERS[code]
            rows.append(dict(대상=f"{label(code)} 고객 {cnt}명", 발송="시즌 시작 첫 주 금요일 19시",
                             메시지=f"지난 시즌 내 추구미는 {josa(c['name'], '이었어요', '였어요')}. {nxt}에도 같을지 "
                                   f"1분 테스트로 다시 확인해 보세요. (다시 하면 쿠폰을 드려요)"))
        self.note("행동", f"알림 초안 {len(rows)}개 생성 → 사장님 승인 후 발송")
        return pd.DataFrame(rows)


AGENTS = [TaggingAgent, RecommendAgent, MoodFilmAgent, ReportAgent, SeasonAgent]
