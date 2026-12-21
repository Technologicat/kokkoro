from . import align
from . import katakana
from . import units
from .chem import read_formulas
from .digits import join_grouped_thousands, read_arxiv_ids
from .num2kana import Convert
from .token import MToken
from typing import List, Optional, Tuple
import jaconv
import pyopenjtalk
import re

M2P = {
chr(12449): 'a', #ァ
chr(12450): 'a', #ア
chr(12451): 'i', #ィ
chr(12452): 'i', #イ
chr(12453): 'u', #ゥ
chr(12454): 'u', #ウ
chr(12455): 'e', #ェ
chr(12456): 'e', #エ
chr(12457): 'o', #ォ
chr(12458): 'o', #オ
chr(12459): 'ka', #カ
chr(12460): 'ga', #ガ
chr(12461): 'ki', #キ
chr(12462): 'gi', #ギ
chr(12463): 'ku', #ク
chr(12464): 'gu', #グ
chr(12465): 'ke', #ケ
chr(12466): 'ge', #ゲ
chr(12467): 'ko', #コ
chr(12468): 'go', #ゴ
chr(12469): 'sa', #サ
chr(12470): 'za', #ザ
chr(12471): 'ɕi', #シ
chr(12472): 'ʥi', #ジ
chr(12473): 'su', #ス
chr(12474): 'zu', #ズ
chr(12475): 'se', #セ
chr(12476): 'ze', #ゼ
chr(12477): 'so', #ソ
chr(12478): 'zo', #ゾ
chr(12479): 'ta', #タ
chr(12480): 'da', #ダ
chr(12481): 'ʨi', #チ
chr(12482): 'ʥi', #ヂ
# chr(12483): '#', #ッ
chr(12484): 'ʦu', #ツ
chr(12485): 'zu', #ヅ
chr(12486): 'te', #テ
chr(12487): 'de', #デ
chr(12488): 'to', #ト
chr(12489): 'do', #ド
chr(12490): 'na', #ナ
chr(12491): 'ni', #ニ
chr(12492): 'nu', #ヌ
chr(12493): 'ne', #ネ
chr(12494): 'no', #ノ
chr(12495): 'ha', #ハ
chr(12496): 'ba', #バ
chr(12497): 'pa', #パ
chr(12498): 'hi', #ヒ
chr(12499): 'bi', #ビ
chr(12500): 'pi', #ピ
chr(12501): 'fu', #フ
chr(12502): 'bu', #ブ
chr(12503): 'pu', #プ
chr(12504): 'he', #ヘ
chr(12505): 'be', #ベ
chr(12506): 'pe', #ペ
chr(12507): 'ho', #ホ
chr(12508): 'bo', #ボ
chr(12509): 'po', #ポ
chr(12510): 'ma', #マ
chr(12511): 'mi', #ミ
chr(12512): 'mu', #ム
chr(12513): 'me', #メ
chr(12514): 'mo', #モ
chr(12515): 'ja', #ャ
chr(12516): 'ja', #ヤ
chr(12517): 'ju', #ュ
chr(12518): 'ju', #ユ
chr(12519): 'jo', #ョ
chr(12520): 'jo', #ヨ
chr(12521): 'ra', #ラ
chr(12522): 'ri', #リ
chr(12523): 'ru', #ル
chr(12524): 're', #レ
chr(12525): 'ro', #ロ
chr(12526): 'wa', #ヮ
chr(12527): 'wa', #ワ
chr(12528): 'i', #ヰ
chr(12529): 'e', #ヱ
chr(12530): 'o', #ヲ
# chr(12531): 'ɴ', #ン
chr(12532): 'vu', #ヴ
chr(12533): 'ka', #ヵ
chr(12534): 'ke', #ヶ
chr(12535): 'va', #ヷ
chr(12536): 'vi', #ヸ
chr(12537): 've', #ヹ
chr(12538): 'vo', #ヺ
}
for o in range(12449, 12449+90):
    assert o in (12483, 12531) or chr(o) in M2P, (o, chr(o))
assert len(M2P) == 88, len(M2P)

M2P.update({
chr(12452)+chr(12455): 'je', #イェ
chr(12454)+chr(12451): 'wi', #ウィ
chr(12454)+chr(12453): 'wu', #ウゥ
chr(12454)+chr(12455): 'we', #ウェ
chr(12454)+chr(12457): 'wo', #ウォ
chr(12461)+chr(12451): 'ᶄi', #キィ
chr(12461)+chr(12455): 'ᶄe', #キェ
chr(12461)+chr(12515): 'ᶄa', #キャ
chr(12461)+chr(12517): 'ᶄu', #キュ
chr(12461)+chr(12519): 'ᶄo', #キョ
chr(12462)+chr(12451): 'ᶃi', #ギィ
chr(12462)+chr(12455): 'ᶃe', #ギェ
chr(12462)+chr(12515): 'ᶃa', #ギャ
chr(12462)+chr(12517): 'ᶃu', #ギュ
chr(12462)+chr(12519): 'ᶃo', #ギョ
chr(12463)+chr(12449): 'Ka', #クァ
chr(12463)+chr(12451): 'Ki', #クィ
chr(12463)+chr(12453): 'Ku', #クゥ
chr(12463)+chr(12455): 'Ke', #クェ
chr(12463)+chr(12457): 'Ko', #クォ
chr(12463)+chr(12526): 'Ka', #クヮ
chr(12464)+chr(12449): 'Ga', #グァ
chr(12464)+chr(12451): 'Gi', #グィ
chr(12464)+chr(12453): 'Gu', #グゥ
chr(12464)+chr(12455): 'Ge', #グェ
chr(12464)+chr(12457): 'Go', #グォ
chr(12464)+chr(12526): 'Ga', #グヮ
chr(12471)+chr(12455): 'ɕe', #シェ
chr(12471)+chr(12515): 'ɕa', #シャ
chr(12471)+chr(12517): 'ɕu', #シュ
chr(12471)+chr(12519): 'ɕo', #ショ
chr(12472)+chr(12455): 'ʥe', #ジェ
chr(12472)+chr(12515): 'ʥa', #ジャ
chr(12472)+chr(12517): 'ʥu', #ジュ
chr(12472)+chr(12519): 'ʥo', #ジョ
chr(12473)+chr(12451): 'si', #スィ
chr(12474)+chr(12451): 'zi', #ズィ
chr(12481)+chr(12455): 'ʨe', #チェ
chr(12481)+chr(12515): 'ʨa', #チャ
chr(12481)+chr(12517): 'ʨu', #チュ
chr(12481)+chr(12519): 'ʨo', #チョ
chr(12482)+chr(12455): 'ʥe', #ヂェ
chr(12482)+chr(12515): 'ʥa', #ヂャ
chr(12482)+chr(12517): 'ʥu', #ヂュ
chr(12482)+chr(12519): 'ʥo', #ヂョ
chr(12484)+chr(12449): 'ʦa', #ツァ
chr(12484)+chr(12451): 'ʦi', #ツィ
chr(12484)+chr(12455): 'ʦe', #ツェ
chr(12484)+chr(12457): 'ʦo', #ツォ
chr(12486)+chr(12451): 'ti', #ティ
chr(12486)+chr(12455): 'ƫe', #テェ
chr(12486)+chr(12515): 'ƫa', #テャ
chr(12486)+chr(12517): 'ƫu', #テュ
chr(12486)+chr(12519): 'ƫo', #テョ
chr(12487)+chr(12451): 'di', #ディ
chr(12487)+chr(12455): 'ᶁe', #デェ
chr(12487)+chr(12515): 'ᶁa', #デャ
chr(12487)+chr(12517): 'ᶁu', #デュ
chr(12487)+chr(12519): 'ᶁo', #デョ
chr(12488)+chr(12453): 'tu', #トゥ
chr(12489)+chr(12453): 'du', #ドゥ
chr(12491)+chr(12451): 'ɲi', #ニィ
chr(12491)+chr(12455): 'ɲe', #ニェ
chr(12491)+chr(12515): 'ɲa', #ニャ
chr(12491)+chr(12517): 'ɲu', #ニュ
chr(12491)+chr(12519): 'ɲo', #ニョ
chr(12498)+chr(12451): 'çi', #ヒィ
chr(12498)+chr(12455): 'çe', #ヒェ
chr(12498)+chr(12515): 'ça', #ヒャ
chr(12498)+chr(12517): 'çu', #ヒュ
chr(12498)+chr(12519): 'ço', #ヒョ
chr(12499)+chr(12451): 'ᶀi', #ビィ
chr(12499)+chr(12455): 'ᶀe', #ビェ
chr(12499)+chr(12515): 'ᶀa', #ビャ
chr(12499)+chr(12517): 'ᶀu', #ビュ
chr(12499)+chr(12519): 'ᶀo', #ビョ
chr(12500)+chr(12451): 'ᶈi', #ピィ
chr(12500)+chr(12455): 'ᶈe', #ピェ
chr(12500)+chr(12515): 'ᶈa', #ピャ
chr(12500)+chr(12517): 'ᶈu', #ピュ
chr(12500)+chr(12519): 'ᶈo', #ピョ
chr(12501)+chr(12449): 'fa', #ファ
chr(12501)+chr(12451): 'fi', #フィ
chr(12501)+chr(12455): 'fe', #フェ
chr(12501)+chr(12457): 'fo', #フォ
chr(12511)+chr(12451): 'ᶆi', #ミィ
chr(12511)+chr(12455): 'ᶆe', #ミェ
chr(12511)+chr(12515): 'ᶆa', #ミャ
chr(12511)+chr(12517): 'ᶆu', #ミュ
chr(12511)+chr(12519): 'ᶆo', #ミョ
chr(12522)+chr(12451): 'ᶉi', #リィ
chr(12522)+chr(12455): 'ᶉe', #リェ
chr(12522)+chr(12515): 'ᶉa', #リャ
chr(12522)+chr(12517): 'ᶉu', #リュ
chr(12522)+chr(12519): 'ᶉo', #リョ
chr(12532)+chr(12449): 'va', #ヴァ
chr(12532)+chr(12451): 'vi', #ヴィ
chr(12532)+chr(12455): 've', #ヴェ
chr(12532)+chr(12457): 'vo', #ヴォ
chr(12532)+chr(12515): 'ᶀa', #ヴャ
chr(12532)+chr(12517): 'ᶀu', #ヴュ
chr(12532)+chr(12519): 'ᶀo', #ヴョ
})
assert len(M2P) == 190, len(M2P)

P2R = [('G','gw'),('j','y'),('K','kw'),('ç','hy'),('ƫ','ty'),('ɕ','sh'),('ɲ','ny'),('ʥ','j'),('ʦ','ts'),('ʨ','ch'),('ᶀ','by'),('ᶁ','dy'),('ᶃ','gy'),('ᶄ','ky'),('ᶆ','my'),('ᶈ','py'),('ᶉ','ry')]

VOWELS = frozenset('aeiou')
assert len(VOWELS) == 5, len(VOWELS)

CONSONANTS = frozenset('bdfgGhjkKmnprstvwzçƫɕɲʥʦʨᶀᶁᶃᶄᶆᶈᶉ')
assert len(CONSONANTS) == 32, len(CONSONANTS)

for k, v in M2P.items():
    assert len(k) in (1, 2), k
    assert len(v) in (1, 2) and v[-1] in VOWELS, v
    if len(k) == 2:
        a, b = k
        assert a in M2P and b in M2P, (a, b)
    if len(v) == 2:
        assert v[0] in CONSONANTS, v
    for old, new in P2R:
        v = v.replace(old, new)

# TODO
M2P['ッ'] = 'ʔ'
M2P['ン'] = 'ɴ'
M2P['ー'] = 'ː'
assert len(M2P) == 193, len(M2P)

# TAILS = frozenset([*[v[-1] for v in M2P.values()], '↓'])
TAILS = frozenset([v[-1] for v in M2P.values()])
assert len(TAILS) == 8, len(TAILS)

PUNCT_MAP = {'«':'“','»':'”','、':',','。':'.','〈':'“','〉':'”','《':'“','》':'”','「':'“','」':'”','『':'“','』':'”','【':'“','】':'”','！':'!','（':'(','）':')','：':':','；':';','？':'?'}
assert all(len(k) == len(v) == 1 for k, v in PUNCT_MAP.items())

PUNCT_VALUES = frozenset('!"(),.:;?—“”…')
assert len(PUNCT_VALUES) == 13, len(PUNCT_VALUES)

PUNCT_STARTS = frozenset('(“')
assert len(PUNCT_STARTS) == 2, len(PUNCT_STARTS)

PUNCT_STOPS = frozenset('!),.:;?”')
assert len(PUNCT_STOPS) == 8, len(PUNCT_STOPS)

# Numbers in Japanese text, with what is read together with them, for `read_numbers_ja`: digits (full-width too),
# with thousands commas and a decimal part, then a unit in Latin letters, a percent sign or a degree sign, then a
# counter (one kanji, or one with 間, or ヶ月); chained, so that a date or a time is one span ("12月19日"), which
# pyopenjtalk needs to read 1日 as tsuitachi in a date.
_JA_DIGITS = "[0-9\uff10-\uff19]"
_JA_NUMBER = rf"{_JA_DIGITS}+(?:[,\uff0c]{_JA_DIGITS}{{3}})*(?:[.\uff0e]{_JA_DIGITS}+)?"
_JA_UNIT = "(?: ?[A-Za-z\u00b5\u03bc\u03a9/\u00b2\u00b3]+|%|\uff05|\u2103|\u00b0C?)?"  # µ μ Ω ² ³; ％ ℃ °
_JA_COUNTER = "(?:[\u30f6\u304b\u30ab]\u6708|[\u4e00-\u9fff]\u9593?)?"  # ヶ月 か月 カ月; a kanji, then 間
_JA_NUMBER_SPAN_RE = re.compile(rf"(?:{_JA_NUMBER}{_JA_UNIT}{_JA_COUNTER})+")
_JA_ISO_DATE_RE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?![\d-])")
_JA_CLOCK_TIME_RE = re.compile(r"(?<![\d:])(\d{1,2}):(\d{2})(?![\d:])")


_JA_KANJI_OR_DIGIT_RE = re.compile("[\u4e00-\u9fff0-9\uff10-\uff19]")
# A phone number, read digit by digit: a leading zero, and groups joined by hyphens ("03-1234-5678", "090-1234-5678").
_JA_PHONE_NUMBER_RE = re.compile(r"(?<!\d)0\d{1,4}-\d{1,4}-\d{3,4}(?![\d-])")
# A range between numbers ("3〜5人", "10時～12時", "3-5"), its mark read as から, as 〜 is read: the wave dash (U+301C),
# the fullwidth tilde (U+FF5E), which Japanese text often has for it, a hyphen or an en dash. Run after the phone
# numbers and ISO dates, which take their own hyphens.
_JA_RANGE_RE = re.compile("(?<=[0-9０-９時分日月年人個回円])\\s*[\u301c\uff5e\\-\u2013]\\s*(?=[0-9０-９])")
# Wave dashes or fullwidth tildes after a kana ("すご〜い", "うわあ〜〜〜"), however many, as one long-vowel mark (ー),
# which is what they stand for there: cutlet reads a wave dash as one only after a hiragana, and the second and later
# ones as pauses.
_JA_LENGTHENING_RE = re.compile("(?<=[\u3041-\u30fa\u30fc])[\u301c\uff5e]+")
_JA_DIGIT_WORDS = ("ぜろ", "いち", "に", "さん", "よん", "ご", "ろく", "なな", "はち", "きゅう")


# The words for the units misaki.units recognizes, by its names: katakana, or kanji where Japanese writes the unit so
# (秒, 分, 時間, 度).
_JA_UNIT_WORDS = {
    "meter": "メートル", "gram": "グラム", "second": "秒", "ampere": "アンペア", "kelvin": "ケルビン", "mole": "モル",
    "candela": "カンデラ", "hertz": "ヘルツ", "newton": "ニュートン", "pascal": "パスカル", "joule": "ジュール",
    "watt": "ワット", "coulomb": "クーロン", "volt": "ボルト", "farad": "ファラド", "ohm": "オーム",
    "siemens": "ジーメンス", "weber": "ウェーバ", "tesla": "テスラ", "henry": "ヘンリー", "lumen": "ルーメン",
    "lux": "ルクス", "becquerel": "ベクレル", "gray": "グレイ", "sievert": "シーベルト", "liter": "リットル",
    "electronvolt": "電子ボルト", "byte": "バイト", "bit": "ビット", "calorie": "カロリー",
    "watt-hour": "ワットジ",  # キロワット時, read kirowattoji; written 時, MeCab reads it toki
    "bar": "バール", "hour": "時間", "minute": "分", "hectare": "ヘクタール", "decibel": "デシベル", "degree": "度",
    "arcminute": "分", "arcsecond": "秒", "degree-celsius": "度", "degree-fahrenheit": "度",
    "foot": "フィート", "yard": "ヤード", "mile": "マイル", "ounce": "オンス", "pound": "ポンド", "gallon": "ガロン",
    "inch": "インチ",
}
# The units whose word changes in a denominator, after 毎: the hour, 時間 alone but 時 in キロメートル毎時. The others
# keep their word (毎秒, 毎分), and are not listed.
_JA_UNIT_WORDS_PER = {"hour": "時"}
_JA_UNIT_PREFIXES = {
    "quetta": "クエタ", "ronna": "ロナ", "yotta": "ヨタ", "zetta": "ゼタ", "exa": "エクサ", "peta": "ペタ", "tera": "テラ",
    "giga": "ギガ", "mega": "メガ", "kilo": "キロ", "hecto": "ヘクト", "deca": "デカ", "deci": "デシ", "centi": "センチ",
    "milli": "ミリ", "micro": "マイクロ", "nano": "ナノ", "pico": "ピコ", "femto": "フェムト", "atto": "アト",
    "zepto": "ゼプト", "yocto": "ヨクト", "ronto": "ロント", "quecto": "クエクト",
    "kibi": "キビ", "mebi": "メビ", "gibi": "ギビ", "tebi": "テビ", "pebi": "ペビ", "exbi": "エクスビ", "zebi": "ゼビ",
    "yobi": "ヨビ", "robi": "ロビ", "quebi": "クエビ",
}
# A length's square and cube, before it (平方メートル); any other power after the unit (アンペア二乗).
_JA_LENGTH_POWER_WORDS = {2: "平方", 3: "立方"}
# A compass direction after an angle ("45° N", "60°10′N"), which Japanese says before it: 北緯45度.
_JA_DIRECTIONS = {"N": "北緯", "S": "南緯", "E": "東経", "W": "西経"}
_JA_DIRECTION_RE = re.compile("(?<![0-9.])(\\d+(?:\\.\\d+)?\u00b0(?: ?\\d+(?:\\.\\d+)?\u2032)?(?: ?\\d+(?:\\.\\d+)?\u2033)?) ?([NSEW])(?![A-Za-z])")
# Counters pyopenjtalk reads together with the number before them, with their sound changes (3分: さんぷん).
_JA_COUNTER_UNITS_RE = re.compile("時間|秒|分|度")
# A number and a unit expression after it: not after another digit or a decimal point, and not followed by a Latin
# letter or a digit, the next character in Japanese text being usually kana or kanji ("5kmです").
_JA_SUPERSCRIPTS = "\u2070\u00b9\u00b2\u00b3\u2074-\u2079"
_JA_MEASURE_RE = re.compile(rf"(?<![0-9.,])(\d+(?:,\d{{3}})*(?:\.\d+)?) ?({units.EXPRESSION})"
                            rf"(?![A-Za-z0-9\u207b{_JA_SUPERSCRIPTS}/\u00b7*\u22c5^])")


def _ja_unit_factor(factor, *, per=False):
    """One factor of a unit in Japanese: its prefix and name, with the power of a length before it and any other power
    after it."""
    name = (_JA_UNIT_WORDS_PER if per else {}).get(factor.base) or _JA_UNIT_WORDS[factor.base]
    word = _JA_UNIT_PREFIXES.get(factor.prefix, "") + name
    if factor.base in units.LENGTHS and factor.exponent in _JA_LENGTH_POWER_WORDS:
        return _JA_LENGTH_POWER_WORDS[factor.exponent] + word
    if factor.exponent == 1:
        return word
    if per and factor.exponent == 2:
        return word + _ja_per(word)  # m/s²: メートル毎秒毎秒, as the SI's Japanese names have it
    return word + ("二乗" if factor.exponent == 2 else f"{Convert(factor.exponent)}乗")


def _ja_per(word):
    """`word` after "per": 毎 before a kanji (毎秒, read as one word), まい before katakana, where 毎 would be read goto."""
    return ("毎" if "\u4e00" <= word[0] <= "\u9fff" else "まい") + word


def _ja_unit_words(unit):
    """A unit expression in Japanese: its numerator's factors joined (ニュートンメートル), then each factor of the
    denominator after "per" (ジュールまいモルまいケルビン, ジュール毎モル毎ケルビン as written)."""
    return "".join(_ja_unit_factor(f) for f in unit.numerator) + "".join(
        _ja_per(_ja_unit_factor(f, per=True)) for f in unit.denominator)


# A chemical formula is read letters and numbers as they stand, in English: H₂O エイチツーオー, CO₂ シーオーツー, as a
# study guide for Japanese schoolchildren has it ("化学式はアルファベットと数字をそのまま読むこともあります"). The letters'
# names, and the counts as English numerals; a count of ten or more follows by extension, no source found giving one.
_JA_LETTER_NAMES = {
    "A": "エー", "B": "ビー", "C": "シー", "D": "ディー", "E": "イー", "F": "エフ", "G": "ジー", "H": "エイチ", "I": "アイ",
    "J": "ジェー", "K": "ケー", "L": "エル", "M": "エム", "N": "エヌ", "O": "オー", "P": "ピー", "Q": "キュー", "R": "アール",
    "S": "エス", "T": "ティー", "U": "ユー", "V": "ブイ", "W": "ダブリュー", "X": "エックス", "Y": "ワイ", "Z": "ゼット",
}
_JA_ENGLISH_ONES = ("", "ワン", "ツー", "スリー", "フォー", "ファイブ", "シックス", "セブン", "エイト", "ナイン")
_JA_ENGLISH_TEENS = ("テン", "イレブン", "トゥエルブ", "サーティーン", "フォーティーン", "フィフティーン", "シックスティーン",
                     "セブンティーン", "エイティーン", "ナインティーン")
_JA_ENGLISH_TENS = ("", "", "トゥエンティ", "サーティ", "フォーティ", "フィフティ", "シックスティ", "セブンティ", "エイティ",
                    "ナインティ")


def _ja_english_number(n):
    """`n`, from 1 to 999, as an English numeral in katakana (トゥエンティワン); larger, as Japanese reads it."""
    if n >= 1000:
        return Convert(n)
    hundreds, rest = divmod(n, 100)
    words = _JA_ENGLISH_ONES[hundreds] + "ハンドレッド" if hundreds else ""
    if 10 <= rest < 20:
        words += _JA_ENGLISH_TEENS[rest - 10]
    elif rest:
        words += _JA_ENGLISH_TENS[rest // 10] + _JA_ENGLISH_ONES[rest % 10]
    return words


def read_numbers_ja(text):
    """Numbers, with their counters and units, written as pyopenjtalk reads them, in hiragana: "12月19日" as
    じゅーにがつ じゅー く にち, "12時15分" as じゅー に じ じゅー ご ふん, "1,000円" as せん えん, "9.81" as
    きゅー てん はち いち, "5km" as ご きろめーとる.

    For the cutlet tokenizer, which reads a number apart from its counter ("12月" as jūni tsuki, "15分" as go bun)
    and does not know thousands commas or decimal points; pyopenjtalk does, and cutlet then reads the katakana in its
    own phonemes. An ISO date is first written as a Japanese one, a clock time with 時 and 分, and ℃ as 度; a phone
    number is read digit by digit, and a range's mark between numbers as から ("3〜5人": さん から ご にん).
    """
    # Before the numbers. A two-letter symbol's names run together, as katakana do (エヌエー), a hyphen being no pause.
    text = read_formulas(text, lambda c: _JA_LETTER_NAMES[c.upper()], _ja_english_number, joiner="")
    text = join_grouped_thousands(text)  # "25 000円", thousands written with spaces, as one number

    def iso(m):
        return f"{int(m.group(1))}年{int(m.group(2))}月{int(m.group(3))}日"

    def clock(m):
        h, mi = int(m.group(1)), int(m.group(2))
        if h > 24 or mi > 59:
            return m.group(0)
        return f"{h}時" + (f"{mi}分" if mi else "")

    text = _JA_ISO_DATE_RE.sub(iso, text)
    text = _JA_CLOCK_TIME_RE.sub(clock, text)
    text = text.replace("\u2103", "度")  # ℃, read as degrees; "C" after it would be read as shī
    def word(w):
        kana = w["pron"].replace("\u2019", "")  # ’, an accent mark
        # A number or a counter in hiragana: cutlet splits a long katakana run wrongly, and drops a mora where it does
        # ("ジューニガツツイタチ" lost the tsu of tsuitachi). A unit (ｋｍ, ％) keeps its katakana, as a loanword is
        # written; in hiragana cutlet would read a へ in it as the particle.
        return jaconv.kata2hira(kana) if _JA_KANJI_OR_DIGIT_RE.search(w["string"]) else kana

    def apart(m, reading):
        # A space before the reading, unless one is there: cutlet joins a particle to hiragana right after it, and
        # reads は in "送料はさん" as ha, part of a word, where it is wa.
        return reading if m.start() == 0 or m.string[m.start() - 1].isspace() else " " + reading

    def reading(written):
        return " ".join(word(w) for w in pyopenjtalk.run_frontend(written.replace(" ", "")))

    def read(m):
        return apart(m, reading(m.group(0)))

    def measure(m):
        # A unit, in words from the parser the languages share; a counter right after the number (秒, 分, 時間, 度) read
        # with it, by pyopenjtalk, the rest of the words left for cutlet.
        number, expression = m.groups()
        maybe_unit, used = units.parse_longest(expression, spaced=m.string[m.start(2) - 1] == " ", after=m.string[m.end():])
        if maybe_unit is None:
            return m.group(0)
        words = _ja_unit_words(maybe_unit)
        counter = _JA_COUNTER_UNITS_RE.match(words)
        head = counter.group(0) if counter else ""
        said = reading(number.replace(",", "") + head)
        if maybe_unit.numerator and maybe_unit.numerator[-1].base == "degree-fahrenheit":
            said = "かし " + said  # 華氏, before the number
        rest = words[len(head):]
        return apart(m, said) + (" " + rest if rest else "") + expression[used:]

    def phone(m):
        # A semicolon between the groups, for a pause at each hyphen. With a comma, Kokoro's Japanese voices paused at
        # the first hyphen of "03-1234-5678" and hardly at the second; a semicolon was heard pausing at both.
        groups = m.group(0).split("-")
        return apart(m, "; ".join(" ".join(_JA_DIGIT_WORDS[int(d)] for d in group) for group in groups))

    # An arXiv identifier, its year and month as a year is said ("26": にじゅうろく, "09": ぜろ きゅう)
    # A space before each part, as before every reading here: a particle before it stays one (は: wa).
    text = read_arxiv_ids(text, lambda s: " " + (Convert(int(s)) if int(s) >= 10 else f"ぜろ {_JA_DIGIT_WORDS[int(s)]}"),
                          _JA_DIGIT_WORDS, point="テン", version=lambda n: f"ブイ {Convert(n)}")
    text = _JA_PHONE_NUMBER_RE.sub(phone, text)
    text = _JA_RANGE_RE.sub("から", text)
    def direction(m):
        # A latitude followed by its longitude gets a comma, for the pause between them, as the other languages have it.
        pause = "、" if re.match(r"\s+\d", m.string[m.end():]) else ""
        return _JA_DIRECTIONS[m.group(2)] + m.group(1) + pause

    text = _JA_DIRECTION_RE.sub(direction, units.normalize(text))
    text = _JA_MEASURE_RE.sub(measure, text)
    return _JA_NUMBER_SPAN_RE.sub(read, text)


# Latin capitals ("EU", "NHK", "Aさん") that no dictionary knows as a word, not part of a mixed-case word ("iPhone"):
# spelled by the letters' names, run together as katakana are (イーユー).
_JA_CAPITALS_RE = re.compile("(?<![A-Za-z])[A-Z]+(?![a-z])")


def spell_capitals_ja(text):
    """`text` with each run of Latin capitals spelled by the letters' names in katakana: "EU" as イーユー."""
    return _JA_CAPITALS_RE.sub(lambda m: "".join(_JA_LETTER_NAMES[c] for c in m.group(0)), text)


# A Latin word, its accented letters included ("Zürich", "München"), which split it otherwise; the Latin-1 block's ×
# and ÷ are no letters.
_JA_LATIN = "A-Za-z\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u024f"
_JA_LATIN_WORD_RE = re.compile(f"(?<![{_JA_LATIN}])[{_JA_LATIN}]+(?![{_JA_LATIN}])")


def _ja_dictionary_reading(word, tagger):
    """The katakana a Japanese dictionary gives a Latin word ("Google": グーグル, "NATO": ナトー), or None: UniDic's,
    through cutlet's tagger, else pyopenjtalk's (its accent mark ’ removed). A word either reads as several words, or
    pyopenjtalk as filler (its letters spelled out), is not known."""
    nodes = list(tagger(word))
    if len(nodes) == 1 and not nodes[0].is_unk and nodes[0].feature.pron:
        return nodes[0].feature.pron
    words = pyopenjtalk.run_frontend(word)
    if len(words) == 1 and words[0]["pos"] != "フィラー" and words[0]["pron"]:
        return words[0]["pron"].replace("\u2019", "")
    return None


class JAG2P:
    def __init__(self, version='cutlet', unk='❓'):
        assert version in ('cutlet', 'pyopenjtalk'), version
        self.version = version
        self.unk = unk
        self.cutlet = None
        if version == 'cutlet':
            from .cutlet import Cutlet
            self.cutlet = Cutlet()

    def _ja_latin_reading(self, word):
        """A Latin word in katakana, or None: from the table of readings; else, for a word in lowercase the English
        dictionary knows, its English pronunciation ("email", and "am", which a Japanese dictionary would read as the
        abbreviation, エーエム); else a Japanese dictionary's ("iPhone": アイフォーン, "NATO": ナトー); else the English
        pronunciation ("Raven": レーブン)."""
        if katakana.listed_reading(word):
            return katakana.listed_reading(word)
        if word.islower() and katakana.english_phonemes(word):
            return katakana.english_katakana(word)
        return _ja_dictionary_reading(word, self.cutlet.tagger) or katakana.english_katakana(word)

    @staticmethod
    def pron2moras(pron: str) -> List[str]:
        moras = []
        for k in pron:
            if k not in M2P: #and k != 'ー':
                continue
            if moras and moras[-1] + k in M2P:
                moras[-1] += k
            else:
                moras.append(k)
        return moras

    def __call__(self, text) -> Tuple[str, Optional[List[MToken]]]:
        if self.cutlet:
            # Word tokens: each a stretch of the text as written, with the phonemes of what is said for it, a number
            # with its counter one token ("12時"); the whole text one token where the words cannot be placed.
            # Latin words after the numbers, whose readers have taken the units ("2GB": ギガバイト), in katakana
            # (`_ja_latin_reading`); then the capitals none of its sources reads, spelled.
            latin = _JA_LATIN_WORD_RE.sub(lambda m: self._ja_latin_reading(m.group(0)) or m.group(0),
                                          read_numbers_ja(text))
            normalized, ps, words = self.cutlet.phonemize(_JA_LENGTHENING_RE.sub("ー", spell_capitals_ja(latin)))
            tokens = align.tokens_by_characters(text, normalized, words) if words else None
            if tokens is None or "".join(t.phonemes + t.whitespace for t in tokens).strip() != ps:
                tokens = [MToken(text=text.strip(), tag="", whitespace="", phonemes=ps)] if ps else []
            return ps, tokens
        tokens = []
        last_a, last_p = 0, ''
        acc, mcount = None, 0
        for word in pyopenjtalk.run_frontend(text):
            pron, mora_size = word['pron'], word['mora_size']
            moras = []
            if mora_size > 0:
                moras = JAG2P.pron2moras(pron)
                assert len(moras) == mora_size or len(moras) + (1 if moras[0] == 'ー' else 0) == mora_size, (moras, mora_size)
            chain_flag = mora_size > 0 and tokens and tokens[-1]._.mora_size > 0 and (word['chain_flag'] == 1 or moras[0] == 'ー')
            if not chain_flag:
                acc, mcount = None, 0
            acc = word['acc'] if acc is None else acc
            accents = []
            for _ in moras:
                mcount += 1
                if acc == 0:
                    accents.append(0 if mcount == 1 else (1 if last_a == 0 else 2))
                elif acc == mcount:
                    accents.append(3)
                elif 1 < mcount < acc:
                    accents.append(1 if last_a == 0 else 2)
                else:
                    accents.append(0)
                last_a = accents[-1]
            assert len(moras) == len(accents)
            surface = word['string']
            if surface in PUNCT_MAP:
                surface = PUNCT_MAP[surface]
            whitespace, phonemes, pitch = '', None, None
            if moras:
                phonemes, pitch = '', ''
                for i, (m, a) in enumerate(zip(moras, accents)):
                    ps = M2P[m] #last_p if m == 'ー' else M2P[m]
                    phonemes += ps
                    pitch += ('_' if a == 0 else ('^' if a == 3 else '-')) * len(ps)
                    # if a in (0, 2):# or all(v not in ps for v in VOWELS):
                    #     phonemes += ps
                    # elif a == 1:
                    #     phonemes += '↑' + ps
                    # else:
                    #     assert a == 3, a
                    #     if i > 0 and accents[i-1] == 0:
                    #         phonemes += '↑'
                    #     elif i == 0 and chain_flag and tokens[-1]._.accents[-1] == 0:
                    #         phonemes += '↑'
                    #     phonemes += ps + '↓'
                    # last_p = ps[-1:]
            elif surface and all(s in PUNCT_VALUES for s in surface):
                phonemes = surface
                if surface[-1] in PUNCT_STOPS:
                    whitespace = ' '
                    if tokens:
                        tokens[-1].whitespace = ''
                elif surface[-1] in PUNCT_STARTS and tokens and not tokens[-1].whitespace:
                    tokens[-1].whitespace = ' '
            if tokens and phonemes is None and surface == '・' or surface and not surface.strip():
                tokens[-1].whitespace = ' '
                continue
            tokens.append(MToken(
                text=surface, tag=word['pos'],
                whitespace=whitespace, phonemes=phonemes,
                _=MToken.Underscore(
                    pron=pron, acc=word['acc'], mora_size=mora_size,
                    chain_flag=chain_flag, moras=moras, accents=accents, pitch=pitch
                )
            ))
        result, pitch = '', ''
        for tk in tokens:
            if tk.phonemes is None:
                result += self.unk + tk.whitespace
                pitch += 'j' * len(self.unk + tk.whitespace)
                continue
            if tk._.mora_size and not tk._.chain_flag and result and result[-1] in TAILS and not tk._.moras[0] == 'ン':
                result += ' '
                pitch += 'j'
            result += tk.phonemes + tk.whitespace
            pitch += (('j' * len(tk.phonemes)) if tk._.pitch is None else tk._.pitch) + 'j' * len(tk.whitespace)
        if tokens and tokens[-1].whitespace and result.endswith(tokens[-1].whitespace):
            result = result[:-len(tokens[-1].whitespace)]
            pitch = pitch[:len(result)]
        return result + pitch, tokens
