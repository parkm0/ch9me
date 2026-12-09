"""Display palettes, kept separate from the character diagnosis model."""
TONES = {
    'spring': {'label': '봄웜톤', 'en': 'Spring warm', 'colors': ['#F0AD85', '#EB8F73', '#F2C951', '#AEC569', '#4DB2AE', '#D2B28B'], 'note': '밝고 따뜻한 색을 경쾌하게 조합해요'},
    'summer': {'label': '여름쿨톤', 'en': 'Summer cool', 'colors': ['#DCB1C3', '#B78AA9', '#B5A4CA', '#A0BAD5', '#A4B8AE', '#B9BEC6'], 'note': '로즈·라벤더·블루를 부드럽게 조합해요'},
    'autumn': {'label': '가을웜톤', 'en': 'Autumn warm', 'colors': ['#BA693B', '#C59C36', '#727A46', '#4A7069', '#8E5138', '#CEB28C'], 'note': '깊은 어스 컬러를 풍부하게 조합해요'},
    'winter': {'label': '겨울쿨톤', 'en': 'Winter cool', 'colors': ['#B81869', '#A3194B', '#2454A7', '#087D63', '#293D62', '#F0F1F4'], 'note': '베리·블루·그린에 선명한 대비를 더해요'},
    'unknown': {'label': '모름', 'en': 'Balanced mix', 'colors': ['#EEE4D3', '#8CA7C0', '#C99FAE', '#A0AE8D', '#BC9976', '#4D5057'], 'note': '균형 잡힌 기본 팔레트로 자유롭게 골라요'},
}

def valid_tone(value):
    return value if value in TONES else 'unknown'

def palette_html(tone):
    item = TONES[valid_tone(tone)]
    chips = ''.join(f'<i style="background:{c}"></i>' for c in item['colors'])
    return f'<div class="tone-palette"><span class="tone-swatches">{chips}</span><span>{item["en"]} / {item["label"]}</span></div>'

def tone_intro_html(tone):
    item = TONES[valid_tone(tone)]
    return palette_html(tone) + f'<p class="question-sub">{item["note"]}로 보기의 색상 조건을 맞췄어요. 디자인과 소재에 집중해 골라보세요.</p>'

# Color hints for styling; these do not claim measured personal-color suitability.
# Order: spring / summer / autumn / winter. Character imagery stays in its original palette.
STYLE_PALETTES = {
    'SC': ['F4E8D0 B08A69 E9AE9A', 'ECEBF0 A09AA1 C5A7B5', 'D8C5A3 805A43 844C47', 'F2F0F3 273A59 913853'],
    'SR': ['F4E8D0 8AA8BD A4AF8D', 'EFF1F4 8FA7BD A1B7B0', 'DACAA9 536C7B 7D8464', 'F2F3F5 34465F 36393F'],
    'SE': ['F1BDA9 F8EBD5 DCC79F', 'DABDCF B4A7C8 C6D6E5', 'BE9394 886A79 C9B69B', 'B33C76 EACDDC 63455E'],
    'NC': ['F0E4CE C0A07D 344961', 'F0F0F4 525F7B A8A0A6', 'B2946A 624A3D 686A4C', 'F3F3F6 223552 742D45'],
    'NR': ['F8EDD6 D9C8AF 9BB3C4', 'F5F6F8 ACBACC D4BCCB', 'DECEB0 9C9180 B09270', 'F4F5F8 555B68 22252D'],
    'NE': ['B4BB96 DCC8A5 9CA878', 'A8B5AE B9BABC 737F8E', '7B8160 AA9671 6C513E', '3D5A50 4D515D 2F4059'],
    'BC': ['DF9E83 F0DFBD 91A17A', 'B58F9D A293AF ABA2A7', 'C29B4D A15F43 674E3D', '842F4B 292B35 E9E4E8'],
    'BR': ['EEE5D3 888C88 789AB2', '8095AC 939BA5 EDF0F5', '51534A 74775B B08A61', '242631 BFC4D2 3857A6'],
    'BE': ['E4957C D8C3A0 B64842', 'BC93AD C7CAD4 8C4A6D', '824A4C A38961 63453E', '8D2E51 C8CCD8 26242D'],
}

def style_palette_html(code, tone):
    tone = valid_tone(tone)
    if tone == 'unknown':
        return '<p class="question-sub">퍼스널컬러를 몰라도 괜찮아요. 캐릭터 무드보드의 대표 컬러부터 자유롭게 입어보세요.</p>'
    index = ['spring','summer','autumn','winter'].index(tone)
    colors = STYLE_PALETTES[code][index].split()
    chips = ''.join(f'<i style="background:#{color}"></i>' for color in colors)
    return f'<div class="tone-palette"><span class="tone-swatches">{chips}</span><span>STYLE × YOUR COLOR / 이 스타일에 더해볼 컬러</span></div>'

# 개편된 스타일용 색 힌트. 진단과 무관하며 상품 사진의 색을 바꾸지 않습니다.
STYLE_PALETTES['NE'] = [
    'F4E8D0 728E83 C78B62', 'E8EDF2 8197AC A9B8B1',
    'DAC9AD 60786F 655F4B', 'EEF0F4 344C73 334B43'
]
STYLE_PALETTES['BE'] = [
    'F2E4D2 CFA394 8F6C61', 'E8D9E1 ABA5B5 6C7080',
    'D9BEA0 997A69 6E4E49', 'F0EBF0 79465D 2D3545'
]
