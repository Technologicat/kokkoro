"""Japanese numbers with their counters and units (misaki.ja.read_numbers_ja), read through pyopenjtalk for the
cutlet tokenizer; and unidic's dictionary, downloaded on first use. Skipped without the `ja` extra."""

import pytest

ja = pytest.importorskip("misaki.ja")


@pytest.fixture(scope="module")
def g2p():
    return ja.JAG2P()


@pytest.mark.parametrize("text, expected", [
    ("12月19日", "じゅーにがつ じゅー く にち"),
    ("12月1日", "じゅーにがつ ついたち"),       # 1日 in a date is tsuitachi
    ("12時15分", "じゅー に じ じゅー ご ふん"),  # the counters read with the number: ji, fun
    ("12:15", "じゅー に じ じゅー ご ふん"),     # a clock time as 時 and 分
    ("2026-12-19", "に せん に じゅー ろく ねん じゅーにがつ じゅー く にち"),  # an ISO date as a Japanese one
    ("1,000円", "せん えん"),                     # a thousands comma
    ("9.81", "きゅー テン はち いち"),            # a decimal point
    ("5km", "ご キロメートル"),                   # a unit in katakana, as a loanword is written
    ("5 km", "ご キロメートル"),
    ("50℃", "ご じゅー ど"),
    ("03-1234-5678", "ぜろ さん; いち に さん よん; ご ろく なな はち"),  # digit by digit, a pause at each hyphen
    ("3〜5人", "さんから ご にん"),                # a range's wave dash as から
    ("3～5人", "さんから ご にん"),                # the fullwidth tilde, often in its place
    ("3-5人", "さんから ご にん"),
    ("10時〜12時", "じゅー じから じゅー に じ"),   # after a counter
    ("2612.19433", " にじゅうろく  じゅうに テン いち きゅう よん さん さん"),  # an arXiv identifier
])
def test_read_numbers(text, expected):
    assert ja.read_numbers_ja(text) == expected


def test_text_without_numbers_is_untouched():
    assert ja.read_numbers_ja("今日は良い天気です。") == "今日は良い天気です。"


@pytest.mark.parametrize("text, written", [
    ("12月1日です。", "じゅーにがつ ついたちです。"),
    ("12時15分です。", "じゅーにじじゅうごふんです。"),
    ("気圧は1013hPaです。", "気圧はせんじゅうさんヘクトパスカルです。"),
])
def test_g2p_reads_as_written_out(g2p, text, written):
    assert g2p(text)[0].replace(" ", "") == g2p(written)[0].replace(" ", "")


def test_unidic_is_downloaded_once_when_missing(tmp_path, monkeypatch):
    unidic = pytest.importorskip("unidic")
    import unidic.download
    from misaki import cutlet
    calls = []
    monkeypatch.setattr(unidic.download, "download_version", lambda *a, **k: calls.append("download"))
    monkeypatch.setattr(unidic, "DICDIR", str(tmp_path))  # an empty directory: no dictionary
    cutlet._ensure_unidic()
    assert calls == ["download"]
    (tmp_path / "mecabrc").write_text("")  # the control: a dictionary in place is not fetched again
    cutlet._ensure_unidic()
    assert calls == ["download"]


def test_particle_before_a_number_stays_wa(g2p):
    phonemes = g2p("送料は3.5%です。")[0]
    assert "βa" in phonemes and "hasa" not in phonemes, phonemes


def test_punctuation_reaches_the_phonemes(g2p):
    assert g2p("今日は、晴れです。")[0] == "kʲoː βa, haɾe desɨ."


@pytest.mark.parametrize("text, expected", [
    ("私は元気です。", "βataɕi βa ɡeŋkʲi desɨ."),        # watashi, not watakushi
    ("私たちは学生です。", "βataɕitaʨi βa ɡakɯseː desɨ."),
    ("良い天気です。", "ii teŋkʲi desɨ."),                # ii, not yoi
    ("良かったです。", "jokaʔta desɨ."),                  # its other forms as the dictionary has them
])
def test_everyday_readings(g2p, text, expected):
    assert g2p(text)[0] == expected


@pytest.mark.parametrize("text, expected", [
    ("ウワ〜〜", "ɯβaː"),       # after katakana, and a run of them: one long vowel
    ("おはよ〜", "ohajoː"),
    ("すご〜い", "sɨɡoːi"),     # inside a word
])
def test_wave_dash_after_kana_is_a_long_vowel(g2p, text, expected):
    assert g2p(text)[0] == expected


def test_a_run_of_wave_dashes_is_no_pause(g2p):
    assert "—" not in g2p("うわあ〜〜〜")[0]


@pytest.mark.parametrize("text", ["今日は12時15分に東京駅で会いましょう。", "「すごい！」と彼は言った。", "送料は300円です。",
                                  "3〜5人が来た。", "うわあ〜〜〜"])
def test_tokens_join_back_to_the_phonemes_and_the_text(g2p, text):
    ps, tokens = g2p(text)
    assert "".join(t.phonemes + t.whitespace for t in tokens).strip() == ps
    assert "".join(t.text for t in tokens) == text


def test_a_number_with_its_counter_is_one_token_as_written(g2p):
    tokens = g2p("今日は12時15分に東京駅で会いましょう。")[1]
    assert [t.text for t in tokens] == ["今日", "は", "12時15分", "に", "東京", "駅", "で", "会い", "ましょう", "。"]


def test_a_particle_before_a_number_stays_apart_from_the_reading(g2p):
    # The number reader puts a space before a reading to keep は a particle; cutlet's dictionary lookup joined the two.
    assert "βa seɴ" in g2p("気圧は1013hPaです。")[0]
    assert "βa ʣeɾo" in g2p("電話は03-1234-5678です。")[0]
    assert [t.text for t in g2p("気圧は1013hPaです。")[1]] == ["気圧", "は", "1013hPa", "です", "。"]


def test_a_number_keeps_its_counter_joined(g2p):
    # The に of じゅー に じ is tagged a particle too, but has a space before it: a reading's own, joined as before.
    assert "ʥɨː ɲiʥi" in g2p("12時15分です。")[0]
    assert "ɡoɲiɴ" in g2p("3〜5人が来た。")[0]


@pytest.mark.parametrize("text, expected", [
    ("9.81m/s²です。", "きゅー テン はち いち メートル毎秒毎秒です。"),  # each denominator factor after 毎
    ("100km/hで走る。", "ひゃく キロメートル毎時で走る。"),  # an hour after 毎 is 時
    ("75J/(mol K)", "なな じゅー ご ジュールまいモルまいケルビン"),  # まい before katakana, which 毎 would make goto
    ("3m²の部屋", "さん 平方メートルの部屋"),  # a length's square before it
    ("1000kg/m³", "せん キログラム毎立方メートル"),
    ("30N·m", "さん じゅー ニュートンメートル"),  # a product joined; N alone was read as "normal"
    ("5A² s", "ご アンペア二乗秒"),
    ("5 kWh", "ご キロワットジ"),
    ("3minかかる", "さん ぷんかかる"),  # a counter read with its number: sanpun
    ("1hの会議", "いち じかんの会議"),
    ("70°Fです", "かし なな じゅー どです"),  # 華氏 before the number
    ("60°10′N 24°56′E", "北緯 ろく じゅー ど じゅっ ぷん、 東経 に じゅー よん ど ご じゅー ろっ ぷん"),
    ("5kmです。", "ご キロメートルです。"),  # as it was
    ("2GBのファイル", "に ギガバイトのファイル"),
])
def test_units(text, expected):
    assert ja.read_numbers_ja(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("水はH2Oです。", "水はエイチ ツー オーです。"),  # beside kana: a formula all the same
    ("二酸化炭素はCO2です。", "二酸化炭素はシー オー ツーです。"),
    ("食塩はNaClです。", "食塩はエヌエー シーエルです。"),  # a two-letter symbol's names run together
    ("カフェインはC₈H₁₀N₄O₂です。", "カフェインはシー エイト エイチ テン エヌ フォー オー ツーです。"),  # subscripts
    ("ブドウ糖はC6H12O6です。", "ブドウ糖はシー シックス エイチ トゥエルブ オー シックスです。"),
    ("COVIDとNaN", "COVIDとNaN"),  # words, not formulas
])
def test_chemical_formulas(text, expected):
    assert ja.read_numbers_ja(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("例えばEUです。", "例えばイーユーです。"),
    ("NHKのニュース", "エヌエイチケーのニュース"),
    ("AさんとBさん", "エーさんとビーさん"),
    ("iPhoneを買った。", "iPhoneを買った。"),  # a mixed-case word is not spelled
])
def test_capitals_are_spelled(text, expected):
    assert ja.spell_capitals_ja(text) == expected


def test_thousands_written_with_spaces_are_one_number():
    assert ja.read_numbers_ja("25 000円です。") == "に まん ご せん えんです。"


def test_a_unit_is_read_before_capitals_are_spelled(g2p):
    assert g2p("容量は2GBです。")[0] == g2p("容量は2ギガバイトです。")[0]


@pytest.mark.parametrize("text, reading", [
    ("NATOとEU。", "ナトーとEU。"),  # a dictionary's word reading before spelling
    ("iPhoneを買った。", "アイフォーンを買った。"),  # pyopenjtalk's, where UniDic has none
    ("Googleで検索した。", "グーグルで検索した。"),
])
def test_a_latin_word_a_dictionary_knows_is_read_as_it(g2p, text, reading):
    assert g2p(text)[0] == g2p(reading)[0]


@pytest.mark.parametrize("text, reading", [
    ("Pythonで書いた。", "パイソンで書いた。"),  # the table of readings
    ("Ravenを使う。", "レーブンを使う。"),  # no dictionary knows it: its English pronunciation
    ("I am.", "アイ アム."),  # lowercase English before a Japanese dictionary, which reads "am" as AM
    ("QFTです。", "キューエフティーです。"),  # capitals no dictionary knows: spelled
])
def test_a_latin_word_no_japanese_dictionary_knows(g2p, text, reading):
    pytest.importorskip("e2k")
    assert g2p(text)[0] == g2p(reading)[0]


def test_a_word_with_accented_letters_is_one_word(g2p):
    # Its ö no longer splits "Göteborg" in two; read as English, being in no table.
    pytest.importorskip("e2k")
    from misaki import katakana
    assert g2p("Göteborgです。")[0] == g2p(katakana.english_katakana("Göteborg") + "です。")[0]


@pytest.mark.parametrize("text, reading", [("Zürichです。", "チューリッヒです。"), ("Munichです。", "ミュンヘンです。"),
                                           ("Jyväskyläです。", "ユヴァスキュラです。")])
def test_a_city_from_the_table(g2p, text, reading):
    assert g2p(text)[0] == g2p(reading)[0]
