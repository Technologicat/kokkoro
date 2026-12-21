"""Word tokens for a normalizing G2P (misaki.align): written words paired with what is said for them."""

from misaki.align import _merged, tokens, tokens_by_characters


def triples(toks):
    return [(t.text, t.phonemes, t.whitespace) for t in toks]


def test_words_left_alone_pair_one_to_one():
    assert triples(tokens("hyvä päivä", ["hyvä", "päivä"], ["hˈyvæ", "pˈæivæ"])) == \
        [("hyvä", "hˈyvæ", " "), ("päivä", "pˈæivæ", "")]


def test_a_rewritten_stretch_is_one_token_as_written():
    toks = tokens("maksaa 12 € nyt", ["maksaa", "kaksitoista", "euroa", "nyt"], ["m", "k", "e", "n"])
    assert triples(toks) == [("maksaa", "m", " "), ("12 €", "k e", " "), ("nyt", "n", "")]


def test_a_numeral_said_as_several_words_keeps_them_in_one_token():
    toks = tokens("on 25", ["on", "kaksikymmentäviisi"], ["on", "kˈaksɪkˌymmentæ vˈiːsɪ"])
    assert triples(toks)[-1] == ("25", "kˈaksɪkˌymmentæ vˈiːsɪ", "")


def test_a_word_not_said_joins_the_one_before_it():
    toks = tokens("päässä – noin", ["päässä", "–", "noin"], ["p", "", "n"])
    assert triples(toks) == [("päässä –", "p", " "), ("noin", "n", "")]


def test_a_first_word_not_said_joins_the_one_after_it():
    toks = tokens("– alku", ["–", "alku"], ["", "a"])
    assert triples(toks) == [("– alku", "a", "")]


def test_punctuation_shared_by_text_and_phonemes_is_a_token_of_its_own():
    toks = tokens('("ei"), kyllä.', ['("ei"),', "kyllä."], ['("ei"),', "kˈylːæ."])
    assert triples(toks) == [("(", "(", ""), ('"', '"', ""), ("ei", "ei", ""), ('"', '"', ""), (")", ")", ""),
                             (",", ",", " "), ("kyllä", "kˈylːæ", ""), (".", ".", "")]


def test_punctuation_the_phonemes_do_not_carry_stays_on_the_word():
    # «» reach the phonemes as curly quotes, so the marks differ and are not split off.
    toks = tokens("«ei»", ["«ei»"], ["“ei”"])
    assert triples(toks) == [("«ei»", "“ei”", "")]


def test_a_mark_alone_is_one_token():
    assert triples(tokens("a — b", ["a", "—", "b"], ["a", "—", "b"])) == [("a", "a", " "), ("—", "—", " "), ("b", "b", "")]


def test_the_phonemes_join_back():
    toks = tokens("Se on 5 km:n päässä – noin.", ["Se", "on", "viiden", "kilometrin", "päässä", "–", "noin."],
                  ["se", "on", "vˈiːdeŋ", "kˌilomˌetrɪm", "pˈæːssæ", "", "nˈoiŋ."])
    joined = "".join(t.phonemes + (" " if t.whitespace else "") for t in toks).strip()
    assert joined == "se on vˈiːdeŋ kˌilomˌetrɪm pˈæːssæ nˈoiŋ."


# Japanese-shaped cases, by hand, without the Japanese stack.

def test_characters_unchanged_pair_word_by_word():
    toks = tokens_by_characters("今日は晴れ。", "今日は晴れ。", [("今日", "kʲoː "), ("は", "βa "), ("晴れ", "haɾe"), ("。", ".")])
    assert triples(toks) == [("今日", "kʲoː", " "), ("は", "βa", " "), ("晴れ", "haɾe", ""), ("。", ".", "")]


def test_a_number_read_in_kana_is_one_token_as_written():
    toks = tokens_by_characters("12時に", " じゅー に じに", [("じゅー", "ʥɨː "), ("に", "ɲi "), ("じ", "ʥi "), ("に", "ɲi")])
    assert triples(toks) == [("12時に", "ʥɨː ɲi ʥi ɲi", "")]


def test_a_single_kana_between_two_changes_is_not_matched_on_its_own():
    # The reading of 2 (に) and the particle に after the number are the same character; matched to each other, the
    # particle would take the number's place in the text.
    opcodes = [("equal", 0, 3, 0, 3), ("replace", 3, 9, 3, 6), ("equal", 9, 10, 6, 7), ("insert", 10, 10, 7, 12)]
    assert _merged(opcodes) == [("equal", 0, 3, 0, 3), ("replace", 3, 10, 3, 12)]
    assert _merged([("replace", 0, 1, 0, 2), ("equal", 1, 3, 2, 4), ("replace", 3, 4, 4, 5)])[1][0] == "equal"


def test_a_word_joined_across_a_space_is_found():
    # cutlet joins に and じ, apart in the normalized text, into one dictionary word.
    toks = tokens_by_characters("2時", " に じ", [("にじ", "ɲiʥi")])
    assert triples(toks) == [("2時", "ɲiʥi", "")]


def test_a_word_not_found_is_none():
    assert tokens_by_characters("今日", "今日", [("明日", "aʃita")]) is None
