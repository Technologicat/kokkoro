"""Finnish text normalization and G2P (misaki.fi): numbers in the case the sentence wants, dates, clock times, units,
abbreviations, and the stress of hyphenated words."""

import pytest

from misaki.fi import FIG2P, normalize_text_fi


def check(text, expected):
    assert normalize_text_fi(text) == expected


class TestNumberCase:
    @pytest.mark.parametrize("text, expected", [
        # agreement with the noun after the number
        ("Ostin sen 3 kaupassa.", "Ostin sen kolmessa kaupassa."),
        # nominative before a partitive singular
        ("Hän osti 30 kirjaa.", "Hän osti kolmekymmentä kirjaa."),
        # after its noun: nominative; a year whole
        ("Se tapahtui vuonna 2014.", "Se tapahtui vuonna kaksituhattaneljätoista."),
        # an explicit ending, with or without its colon
        ("Matka 33:een maahan.", "Matka kolmeenkymmeneenkolmeen maahan."),
        ("Se on 5:nnessä kerroksessa.", "Se on viidennessä kerroksessa."),
        ("Hän sijoittui 7:ään.", "Hän sijoittui seitsemään."),
    ])
    def test_case(self, text, expected):
        check(text, expected)

    def test_ordinal_before_a_lowercase_word(self):
        check("Asun 5. kerroksessa.", "Asun viidennessä kerroksessa.")
        check("Poistu 2. liittymästä.", "Poistu toisesta liittymästä.")

    def test_range_inflects_both_numbers(self):
        check("Palaan 2-5 viikon kuluttua.", "Palaan kahden viiva viiden viikon kuluttua.")
        check("Se on 2–5 km päässä.", "Se on kahden viiva viiden kilometrin päässä.")
        check("Se maksaa 2-5 €.", "Se maksaa kaksi viiva viisi euroa.")
        check("Sivut 12\u201215.", "Sivut kaksitoista viiva viisitoista.")  # a figure dash

    def test_period_ending_the_sentence_is_kept(self):
        check("Niitä on 5. Ei enempää.", "Niitä on viisi. Ei enempää.")

    def test_decimal(self):
        check("Arvo on 3,07.", "Arvo on kolme pilkku nolla seitsemän.")

    def test_compound(self):
        check("Hän on 11-vuotias.", "Hän on yksitoistavuotias.")
        check("Hän on 11\u2011vuotias.", "Hän on yksitoistavuotias.")  # a non-breaking hyphen
        check("Lapset ovat 12- ja 13-vuotiaita.", "Lapset ovat kaksitoista- ja kolmetoistavuotiaita.")

    def test_comma_after_a_number(self):
        check("Väkiluku on 25 000, ei 1 000 000.", "Väkiluku on kaksikymmentäviisituhatta, ei miljoona.")


class TestDatesAndTimes:
    DATE = "yhdeksästoista joulukuuta kaksituhattakaksikymmentäkuusi"

    @pytest.mark.parametrize("date", ["19.12.2026", "2026-12-19", "19. joulukuuta 2026"])
    def test_date(self, date):
        check(f"Kokous on {date} alkaen.", f"Kokous on {self.DATE} alkaen.")

    def test_date_without_year(self):
        check("Kokous on 19.12.", "Kokous on yhdeksästoista joulukuuta.")
        check("Kokous on 19.12. alkaen.", "Kokous on yhdeksästoista joulukuuta alkaen.")

    def test_not_a_date(self):
        words = normalize_text_fi("Kokous on 2026-19-12.")  # no month 19
        assert "joulukuuta" not in words and "yhdeksäntoista" in words, words

    @pytest.mark.parametrize("text, expected", [
        ("klo 12.15", "kello kaksitoista viisitoista"),
        ("klo 12", "kello kaksitoista"),
        ("klo 12.00", "kello kaksitoista"),
        ("klo 9.05", "kello yhdeksän nolla viisi"),
        ("klo 09.05", "kello yhdeksän nolla viisi"),
        ("09:05", "yhdeksän nolla viisi"),
        ("klo 24.00", "kello kaksikymmentäneljä"),
        ("klo 9.05–10.30", "kello yhdeksän nolla viisi viiva kymmenen kolmekymmentä"),
        ("Kello on 9.30.", "Kello on yhdeksän kolmekymmentä."),
        ("kello oli jo 23.45", "kello oli jo kaksikymmentäkolme neljäkymmentäviisi"),
        ("kello on n. 9.30", "kello on noin yhdeksän kolmekymmentä"),
        ("12:30", "kaksitoista kolmekymmentä"),
    ])
    def test_time(self, text, expected):
        check(f"Alkaa {text} tänään.", f"Alkaa {expected} tänään.")


class TestDigitGroups:
    def test_phone_number(self):
        check("Soita 040 123 4567.", "Soita nolla neljä nolla yksi kaksi kolme neljä viisi kuusi seitsemän.")

    def test_range(self):
        check("Sivut 12-15 ja vuodet 2014–2015.",
              "Sivut kaksitoista viiva viisitoista ja vuodet kaksituhattaneljätoista viiva kaksituhattaviisitoista.")


class TestUnits:
    @pytest.mark.parametrize("text, expected", [
        ("1 €", "yksi euro"), ("25 €", "kaksikymmentäviisi euroa"), ("5€", "viisi euroa"),
        ("1,5 %", "yksi pilkku viisi prosenttia"), ("50 km", "viisikymmentä kilometriä"),
        ("21 kg", "kaksikymmentäyksi kiloa"),
        ("15 m/s", "viisitoista metriä sekunnissa"), ("100 km/h", "sata kilometriä tunnissa"),
        ("9,81 m/s²", "yhdeksän pilkku kahdeksankymmentäyksi metriä sekunnissa toiseen"),
        ("2 m/s2", "kaksi metriä sekunnissa toiseen"),
        ("5 m³", "viisi kuutiometriä"), ("338 000 km²", "kolmesataakolmekymmentäkahdeksantuhatta neliökilometriä"),
        ("50 cm3", "viisikymmentä kuutiosenttimetriä"),
    ])
    def test_unit(self, text, expected):
        check(f"Se on {text} nyt.", f"Se on {expected} nyt.")

    @pytest.mark.parametrize("text, expected", [
        ("Kauppa on 50 km päässä.", "Kauppa on viidenkymmenen kilometrin päässä."),
        ("Se on 3 m mittainen.", "Se on kolmen metrin mittainen."),
        ("Hinta nousi 5 %:n verran.", "Hinta nousi viiden prosentin verran."),
        ("Ajoin 10 km:ssä.", "Ajoin kymmenessä kilometrissä."),
        ("Maksoin 5 €:lla.", "Maksoin viidellä eurolla."),
        ("Se on 1 km:n päässä.", "Se on yhden kilometrin päässä."),
        ("Tuuli puhalsi 15 m/s:n nopeudella.", "Tuuli puhalsi viidentoista metrin sekunnissa nopeudella."),
        # a word starting like a postposition is not one
        ("Se on 5 km pääkaupungista.", "Se on viisi kilometriä pääkaupungista."),
        ("Siihen on 5 min aikaa.", "Siihen on viisi minuuttia aikaa."),
    ])
    def test_unit_case(self, text, expected):
        check(text, expected)

    @pytest.mark.parametrize("text, expected", [
        ("5 mm²", "viisi neliömillimetriä"), ("3 \u00b5m", "kolme mikrometriä"), ("3 \u03bcm", "kolme mikrometriä"),
        ("1013 hPa", "tuhatkolmetoista hehtopaskalia"), ("230 V", "kaksisataakolmekymmentä volttia"),
        ("5 kN", "viisi kilonjyyttonia"), ("2 TB", "kaksi teratavua"), ("4 GHz", "neljä gigahertsiä"),
        ("2 cl", "kaksi senttilitraa"), ("1 mA", "yksi milliampeeri"),
        ("5 pm", "viisi pikometriä"),
        ("500 lx", "viisisataa luksia"), ("5 µF", "viisi mikrofaradia"), ("20 dB", "kaksikymmentä desibeliä"),
        ("5 ha", "viisi hehtaaria"), ("3 GeV", "kolme gigaelektronivolttia"), ("5 s⁰", "viisi sekuntia nollanteen"),
        ("5 ft", "viisi jalkaa"), ("60 mph", "kuusikymmentä mailia tunnissa"), ("100 kph", "sata kilometriä tunnissa"),
        ("45° 30′ 15″", "neljäkymmentäviisi astetta kolmekymmentä kaariminuuttia viisitoista kaarisekuntia"),
        ("300 K", "kolmesataa kelviniä"), ("5 S", "viisi siimensiä"),
        ("5 Gy", "viisi greitä"), ("2 mH", "kaksi millihenriä"), ("5 MBq", "viisi megabekkereliä"),
        ("70 °F", "seitsemänkymmentä faarenhaitastetta"),
    ])
    def test_si_unit(self, text, expected):
        check(f"Se on {text} nyt.", f"Se on {expected} nyt.")

    @pytest.mark.parametrize("text, expected", [
        ("5 kg m/s²", "viisi kilogrammametriä per sekunti toiseen"),
        ("75 J/(mol K)", "seitsemänkymmentäviisi joulea per moolikelvin"),
        ("50 s⁻¹", "viisikymmentä per sekunti"),
        ("30 N·m", "kolmekymmentä njyyttonmetriä"),
        ("1000 kg/m³", "tuhat kilogrammaa per kuutiometri"),
        ("3 kWh/m²", "kolme kilowattituntia per neliömetri"),
        ("2 Pa·s", "kaksi paskalsekuntia"),
        ("5 A² s", "viisi ampeeri toiseen sekuntia"),
        ("5 A²·s/kg", "viisi ampeeri toiseen sekuntia per kilogramma"),
        ("5 kg·s²", "viisi kilogrammasekuntia toiseen"),  # an exponent on the last factor ends nothing
        ("15 m/s", "viisitoista metriä sekunnissa"),  # the everyday reading, from the table
    ])
    def test_composite_unit(self, text, expected):
        check(f"Arvo on {text} nyt.", f"Arvo on {expected} nyt.")

    def test_composite_unit_case(self):
        check("Voiman 5 N·m:n verran.", "Voiman viiden njyyttonmetrin verran.")
        check("Arvo 5 A² s:n verran.", "Arvo viiden ampeeri toiseen sekunnin verran.")

    def test_spaced_symbols_alone_are_not_a_product(self):
        check("Matka 5 m on pitkä.", "Matka viisi metriä on pitkä.")

    @pytest.mark.parametrize("text, expected", [
        ("Kotikatu 5 A 12", "Kotikatu viisi A kaksitoista"),  # a staircase, not amperes
        ("Kotikatu 5 C 12", "Kotikatu viisi C kaksitoista"),  # a staircase, not coulombs
        ("Kotikatu 5 B 12", "Kotikatu viisi B kaksitoista"),  # a staircase, not bytes
        ("Tulos oli 5K", "Tulos oli 5K"),                       # written solid: thousands, not kelvins
    ])
    def test_not_a_unit(self, text, expected):
        check(text, expected)

    def test_laughter_after_a_number_is_not_hectares(self):
        check("Sain 5 ha ha ha!", "Sain viisi ha ha ha!")
        check("Pelto on 5 ha, ha ha!", "Pelto on viisi hehtaaria, ha ha!")

    @pytest.mark.parametrize("text, expected", [
        ("Tarvitsen 5 A sulakkeen.", "Tarvitsen viiden ampeerin sulakkeen."),  # a bare A, licensed by the noun
        ("Se on 5 A sulake.", "Se on viiden ampeerin sulake."),
        ("Ostin 10 m köyden.", "Ostin kymmenen metrin köyden."),               # a ready-made rope
        ("Ostin 10 m köyttä.", "Ostin kymmenen metriä köyttä."),               # rope by the meter: a quantity
        ("Ostin 100 W lampun.", "Ostin sadan watin lampun."),
        ("Se on 2 l pullo.", "Se on kahden litran pullo."),
        ("Ostin 5 kg sokeria.", "Ostin viisi kiloa sokeria."),
        ("Ajoin 100 km tunnissa.", "Ajoin sata kilometriä tunnissa."),   # a locative: a rate
        ("Se on 5 km keskustasta.", "Se on viisi kilometriä keskustasta."),  # a distance from
        ("Se on 5 km keskustaan.", "Se on viisi kilometriä keskustaan."),    # a distance to
        ("Se on 5 m pitkä.", "Se on viisi metriä pitkä."),               # an adjective
        ("Kotikatu 5 A on punainen.", "Kotikatu viisi A on punainen."),  # a verb: the staircase stays
    ])
    def test_genitive_before_a_noun(self, text, expected):
        check(text, expected)

    def test_a_space_is_a_product(self):
        check("Momentti on 30 N m.", "Momentti on kolmekymmentä njyyttonmetriä.")
        check("Momentti on 30 Nm.", "Momentti on kolmekymmentä njyyttonmetriä.")

    def test_a_word_after_a_unit_stays_a_word(self):
        check("Kasvoi 5 m as well.", "Kasvoi viisi metriä as well.")
        check("Suunta on 45° N.", "Suunta on neljäkymmentäviisi astetta pohjoista leveyttä.")

    @pytest.mark.parametrize("text", ["45° 30′ 15″", "45°30′15″", "45° 30' 15\"", "45°30'15\""])
    def test_an_angle_in_any_notation(self, text):
        check(f"Kulma on {text}.",
              "Kulma on neljäkymmentäviisi astetta kolmekymmentä kaariminuuttia viisitoista kaarisekuntia.")

    def test_coordinates(self):
        check("Helsingin koordinaatit ovat 60°10′N 24°56′E.",
              "Helsingin koordinaatit ovat kuusikymmentä astetta kymmenen kaariminuuttia pohjoista leveyttä, "
              "kaksikymmentäneljä astetta viisikymmentäkuusi kaariminuuttia itäistä pituutta.")
        check("Kotikatu 5 N", "Kotikatu viisi N")  # no angle before it: no direction
        check("Lämpö on 70 °F.", "Lämpö on seitsemänkymmentä faarenhaitastetta.")  # F: not a direction

    def test_feet_and_inches(self):
        check("Hän oli 6'3\" pitkä.", "Hän oli kuusi jalkaa kolme tuumaa pitkä.")

    def test_an_alias_takes_its_case_too(self):
        check("Se on 5 kph päässä.", "Se on viiden kilometrin tunnissa päässä.")

    def test_unit_ending_a_sentence(self):
        check("Arvo oli 5 milj. Se riitti.", "Arvo oli viisi miljoonaa. Se riitti.")
        check("Sadetta tuli 5 mm.", "Sadetta tuli viisi millimetriä.")  # not "mm." (muun muassa)
        check("Hinta on 500 ¥.", "Hinta on viisisataa jeniä.")


class TestAbbreviations:
    def test_written(self):
        check("Esim. EU:n kanta, jne. Sitten kotiin.", "Esimerkiksi ee-uun kanta, ja niin edelleen. Sitten kotiin.")

    def test_before_number_only(self):
        check("Matkaa on n. 50 km.", "Matkaa on noin viisikymmentä kilometriä.")
        check("Ks. ss. 12–15 ja s. 7.", "Katso sivut kaksitoista viiva viisitoista ja sivu seitsemän.")
        check("Kirjain n. on lyhyt.", "Kirjain n. on lyhyt.")

    @pytest.mark.parametrize("text, expected", [
        ("EU", "ee-uu"), ("EUn", "ee-uun"), ("EU:n", "ee-uun"), ("YK:ssa", "yy-koossa"),
        ("ASEANin", "aseanin"),  # from the table, its stem taking the ending
        ("NATOn", "naton"),      # not in the table, easy to say as a word
        ("SDP:n", "äs-dee-peen"),  # not in the table, spelled
        ("ECR:n", "ee-see-ärrän"),  # spelled, a consonant-final letter name before an ending
    ])
    def test_acronym(self, text, expected):
        check(f"Se on {text} asia.", f"Se on {expected} asia.")

    @pytest.mark.parametrize("text, expected", [
        # An ending inflected from the expanded form is said as the letters take it.
        ("EU:iin", "ee-uuhun"), ("EU:hun", "ee-uuhun"), ("SDP:een", "äs-dee-peehen"), ("Oyj:öön", "oo-yy-jiihin"),
        ("GPS:ään", "gee-pee-ässään"), ("NATOon", "natoon"),
        # Harmony by the last letter's name.
        ("HS:ssa", "hoo-ässässä"), ("CD:lla", "see-deellä"), ("EU:ssä", "ee-uussa"),
        ("HS:ta", "hoo-ässää"), ("EU:tä", "ee-uuta"),
        # A short vowel and an n is a genitive.
        ("OLAFin", "olafin"), ("ASEANin", "aseanin"), ("OLAFinkin", "olafinkin"),
        # Clitics after the case, in the reading's harmony; "han" a clitic unless the stem ends in a.
        ("EU:iinkin", "ee-uuhunkin"), ("EU:hunkin", "ee-uuhunkin"), ("EU:iinkinköhän", "ee-uuhunkinkohan"),
        ("HS:ssakin", "hoo-ässässäkin"), ("EU:han", "ee-uuhan"), ("USA:han", "uues-aahan"),
    ])
    def test_ending_said_as_the_letters_take_it(self, text, expected):
        check(f"Se on {text} asia.", f"Se on {expected} asia.")

    @pytest.mark.parametrize("text, expected", [
        ("KD", "kristillisdemokraatit"), ("KD:n", "kristillisdemokraattien"), ("KD:hen", "kristillisdemokraatteihin"),
        ("PS:ssä", "perussuomalaisissa"), ("PS:ää", "perussuomalaisia"), ("PS:lle", "perussuomalaisille"),
        ("PS:ttä", "perussuomalaisitta"),
    ])
    def test_expanded(self, text, expected):
        check(f"Puhe {text} kannasta.", f"Puhe {expected} kannasta.")

    def test_after_number_only(self):
        check("Rooma perustettiin 753 eaa. Se kasvoi.",
              "Rooma perustettiin seitsemänsataaviisikymmentäkolme ennen ajanlaskun alkua. Se kasvoi.")
        check("Vuonna 79 jaa. purkautui Vesuvius.",
              "Vuonna seitsemänkymmentäyhdeksän jälkeen ajanlaskun alun purkautui Vesuvius.")
        check("Rooma perustettiin 753 e.a.a. Se kasvoi.",
              "Rooma perustettiin seitsemänsataaviisikymmentäkolme ennen ajanlaskun alkua. Se kasvoi.")
        check("Vuonna 79 j.a.a. purkautui Vesuvius.",
              "Vuonna seitsemänkymmentäyhdeksän jälkeen ajanlaskun alun purkautui Vesuvius.")
        check("Vuonna 753 EAA ja 79 JAA.",
              "Vuonna seitsemänsataaviisikymmentäkolme ennen ajanlaskun alkua ja seitsemänkymmentäyhdeksän jälkeen "
              "ajanlaskun alun.")
        check("Jaa. Jaa kakku.", "Jaa. Jaa kakku.")

    def test_not_expanded_in_a_compound(self):
        check("Haku KD-puusta.", "Haku koo-dee-puusta.")

    @pytest.mark.parametrize("text, expected", [
        ("Nokia Oy", "Nokia oo-yy"), ("Firma OY", "Firma oo-yy"),
        ("Nokia Oyj:n", "Nokia oo-yy-jiin"), ("Firma Ky:ssä", "Firma koo-yyssä"),
        ("Virtanen Ay", "Virtanen aa-yy"), ("Kerho ry:lle", "Kerho är-yylle"),
        ("Kerho RY", "Kerho är-yy"),
    ])
    def test_company_forms(self, text, expected):
        check(f"Se on {text} asia.", f"Se on {expected} asia.")

    def test_ay_liike_is_not_a_company_form(self):
        assert "aa-yy" not in normalize_text_fi("Se on ay-liikkeen asia.")

    def test_postscript(self):
        check("Terveisin Matti. P.S. Muista.", "Terveisin Matti. Pee-äs Muista.")


@pytest.fixture(scope="module")
def g2p():
    return FIG2P()


class TestFormulas:
    @pytest.mark.parametrize("text, expected", [
        ("Kofeiini on C₈H₁₀N₄O₂.", "Kofeiini on see kahdeksan hoo kymmenen än neljä oo kaksi."),
        ("Vesi on H2O.", "Vesi on hoo kaksi oo."),
        ("Hopeaoksidi on Ag2O.", "Hopeaoksidi on aa-gee kaksi oo."),
    ])
    def test_formula(self, text, expected):
        check(text, expected)


class TestG2P:
    def test_hyphenated_word_has_one_primary_stress(self, g2p):
        phonemes, _ = g2p("EU")
        assert phonemes.count("ˈ") == 1 and "ˌ" in phonemes, phonemes

    def test_plain_text_is_espeaks(self, g2p):
        phonemes, _ = g2p("Hyvää päivää.")
        assert phonemes == g2p.espeak("Hyvää päivää.")[0]


def test_spoken_operator_has_a_secondary_stress(g2p):
    phonemes = g2p("Se kestää 2–3 tuntia.")[0]
    assert "vˌiːva" in phonemes, phonemes       # a range's dash, inside a number
    phonemes = g2p("Se on 9,81 metriä.")[0]
    assert "pˌilkːu" in phonemes, phonemes      # a decimal point
    phonemes = g2p("Lauseesta puuttuu pilkku.")[0]
    assert "pˈilkːu" in phonemes, phonemes      # the word itself keeps its stress


@pytest.mark.parametrize("text, expected", [
    ("Ulkona on -5 °C.", "Ulkona on miinus viisi astetta."),
    ("Ulkona on \u22125 °C.", "Ulkona on miinus viisi astetta."),  # the minus sign
    ("Huomenna +3 °C.", "Huomenna plus kolme astetta."),
    ("Lämpötila laski -12 asteeseen.", "Lämpötila laski miinus kahteentoista asteeseen."),  # the case as without
    ("Väli (-1, 1).", "Väli (miinus yksi, yksi)."),
    ("Se kestää 2-3 tuntia.", "Se kestää kaksi viiva kolme tuntia."),  # a range's hyphen is no sign
    ("Koodi A-5.", "Koodi A-viisi."),  # nor one after a letter
])
def test_sign(text, expected):
    assert normalize_text_fi(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("Lämpötila laski -12,3 asteeseen.", "Lämpötila laski miinus kahteentoista pilkku kolmeen asteeseen."),
    ("Lämpötila laski 3,008 asteeseen.", "Lämpötila laski kolmeen pilkku nolla nolla kahdeksaan asteeseen."),
    ("Hän juoksi 2,5 kilometrissä.", "Hän juoksi kahdessa pilkku viidessä kilometrissä."),  # a half too
    ("Kerroin on 9,81.", "Kerroin on yhdeksän pilkku kahdeksankymmentäyksi."),
    ("Se on 3,5:een asti.", "Se on kolmeen pilkku viiteen asti."),  # an ending written on it
])
def test_decimal_inflects_in_both_parts(text, expected):
    assert normalize_text_fi(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("Sen ID on 2612.19433.",
     "Sen ii-dee on kaksi kuusi kaksitoista piste yksi yhdeksän neljä kolme kolme."),
    ("Katso 0905.1234v2.", "Katso nolla yhdeksän nolla viisi piste yksi kaksi kolme neljä vee kaksi."),  # month < 10
    ("Katso 2012.01234.", "Katso kaksikymmentä kaksitoista piste nolla yksi kaksi kolme neljä."),  # a round decade
    ("Katso 1503.01234.", "Katso viisitoista nolla kolme piste nolla yksi kaksi kolme neljä."),  # a teen
    ("1234.5678 ei ole arvo.", "1234.5678 ei ole arvo."),  # no month 34: not an identifier
])
def test_arxiv_identifier(text, expected):
    assert normalize_text_fi(text) == expected


def test_unit_after_a_number_has_a_secondary_stress(g2p):
    phonemes = g2p("Mökille on 12 km:n matka, jonka ajaa 40 min:ssa.")[0]
    assert "kˌilomˌetrɪn" in phonemes, phonemes   # from the SI units
    assert "mˌinuːtˌissa" in phonemes, phonemes   # before a period
    phonemes = g2p("Alennus on 20 %, hinta 5 €.")[0]
    assert "prˌosentːˌia," in phonemes, phonemes  # from the unit table, before a comma
    assert "ˌeuroa" in phonemes, phonemes
    phonemes = g2p("Ulkona on viisi astetta.")[0]
    assert "ˈastetːa" in phonemes, phonemes       # written in the text, it keeps its stress


def test_secondary_mark_is_not_in_the_normalized_text():
    assert "\u2063" not in normalize_text_fi("Se kestää 2–3 tuntia, 9,81 metriä, 12 km.")


def test_a_numerals_parts_join_to_the_word():
    # The numeral is written as its parts, which FIG2P stresses each; joined, they must be the word num2words writes.
    from num2words import num2words
    from misaki.fi import _PART_MARK, _SECONDARY_MARK, _cardinal, _ordinal
    for case in ("nominative", "genitive", "partitive", "illative", "inessive", "essive", "translative"):
        for n in range(0, 10000, 7):  # every residue of each part, in a few seconds
            for numeral, to in ((_cardinal(n, case, year=True), "cardinal"), (_ordinal(max(n, 1), case), "ordinal")):
                word = numeral.replace(_PART_MARK, "").replace(_SECONDARY_MARK, "")
                whole = num2words(max(n, 1) if to == "ordinal" else n, lang="fi", to=to, case=case).replace(" ", "")
                assert word == whole, (n, case, to)


def test_each_part_of_a_numeral_has_a_stress_and_a_years_thousand_a_secondary(g2p):
    phonemes = g2p("Tiheys on 997 kg/m³.")[0]
    assert "ˈyhdeksˌænsataː ˈyhdeksˌæŋkymmˌentæ sˈeitsemæŋ" in phonemes, phonemes
    phonemes = g2p("Vuonna 1995 talvi oli kylmä.")[0]
    assert "tˌuhat ˈyhdeksˌænsataː ˈyhdeksˌæŋkymmˌentæ vˈiːsɪ" in phonemes, phonemes
    assert "kˌaksɪtuhˌatːa kˈaksɪkˌymmentæ kˈuːsɪ" in g2p("Kokous on 19.12.2026.")[0]   # a date's year
    assert g2p("Hinta on 1500 euroa.")[0].count("tˈuhat") == 1   # an amount keeps its thousand


@pytest.mark.parametrize("text", ["Lorentz alkoi vuodesta 1892 kehittää teoriaa.", "Hinnat nousivat vuoteen 1995 asti.",
                                  "Vuoden 1995 alussa satoi.", "Vuosi 1995 oli kylmä.", "Ennen vuotta 1995 oli toisin."])
def test_a_number_after_any_case_of_vuosi_is_a_year(g2p, text):
    assert "tˌuhat" in g2p(text)[0]


@pytest.mark.parametrize("text", ["Vuosina 1990–1995 talvet olivat kylmiä.", "Vuosien 1990 ja 1995 välillä.",
                                  "Vuonna 1990–1995 oli lamaa."])
def test_both_years_of_a_pair_are_years(g2p, text):
    phonemes = g2p(text)[0]
    assert phonemes.count("tˌuhat") == 2 and "tˈuhat" not in phonemes, phonemes


def test_an_amount_joined_to_an_amount_is_no_year(g2p):
    assert g2p("Hinta oli 1500 ja 2000 euroa.")[0].count("tˌuhat") == 0


def test_a_small_number_after_vuoden_is_read_as_before(g2p):
    text = "Vuoden 3 ensimmäisen kuukauden aikana satoi."
    assert normalize_text_fi(text) == "Vuoden kolmen ensimmäisen kuukauden aikana satoi."


def test_a_zero_width_space_in_the_text_is_not_a_part_mark():
    assert normalize_text_fi("puna\u200bviini") == "punaviini"


@pytest.mark.parametrize("name", ["fi_readings.tsv", "fi_expansions.tsv"])
def test_tables_are_sorted_without_duplicates(name):
    # Alphabetical, case-insensitively, so that a contributor can see at a glance whether an abbreviation is there.
    import importlib.resources
    from misaki import data
    rows = (importlib.resources.files(data) / name).read_text(encoding="utf-8").splitlines()[1:]
    keys = [row.split("\t")[0] for row in rows]
    assert len(keys) == len(set(keys)), f"{name}: a duplicate abbreviation"
    for before, after in zip(keys, keys[1:]):
        assert (before.casefold(), before) < (after.casefold(), after), \
            f"{name}: {after!r} is out of alphabetical order; it belongs before {before!r}"


class TestTokens:
    @pytest.mark.parametrize("text", [
        "Hinta on 12 € tänään, eikö?",
        "Se on 5 km:n päässä – noin 2-5 viikkoa.",  # a sentence dash
        "Hän tuli - ja meni.",  # a spaced hyphen
        "1234.5678 ei ole arvo.",  # digits espeak reads as several words
        "Tulos oli 5K",
        "EU:n jäsenmaat (25 kpl) sanoivat: \"ei\".",
        "Vuonna 1995 hän oli 11-vuotias.",
        "Esim. KD:n ja SDP:n kannatus, klo 12.15.",
        "ärrän kanta",
    ])
    def test_tokens_join_back_to_the_phonemes_and_the_text(self, g2p, text):
        phonemes, tokens = g2p(text)
        assert "".join(t.phonemes + (" " if t.whitespace else "") for t in tokens).strip() == phonemes
        assert "".join(t.text + t.whitespace for t in tokens).split() == text.split()

    def test_a_rewritten_stretch_is_one_token_as_written(self, g2p):
        tokens = g2p("Hinta on 12 € tänään.")[1]
        assert [t.text for t in tokens] == ["Hinta", "on", "12 €", "tänään", "."]
        assert tokens[2].phonemes == "kˈaksɪtˌoista ˌeuroa"

    def test_digits_espeak_reads_as_several_words_leave_the_rest_stressed(self, g2p):
        # espeak writes two words for "5K", one more than the text has; each word is then counted alone, and the unit
        # keeps its secondary stress.
        phonemes, tokens = g2p("Tulos oli 5K, matka 5 km.")
        assert "vˈiːsɪ kˌilomˌetrɪæ" in phonemes, phonemes
        assert [t.text for t in tokens] == ["Tulos", "oli", "5K", ",", "matka", "5 km", "."]

    def test_a_sentence_dash_is_an_em_dash(self, g2p):
        assert normalize_text_fi("Hän näki sen – huone oli tyhjä.") == "Hän näki sen \u2014 huone oli tyhjä."
        assert normalize_text_fi("Hän näki sen - huone oli tyhjä.") == "Hän näki sen \u2014 huone oli tyhjä."
        assert normalize_text_fi("12- ja 13-vuotiaita") == "kaksitoista- ja kolmetoistavuotiaita"  # not spaced
        assert normalize_text_fi("Sivut 12 – 15.") == "Sivut kaksitoista viiva viisitoista."  # a range's
        assert normalize_text_fi("– Tule tänne!") == "– Tule tänne!"  # a line of dialogue
        tokens = g2p("Hän tuli – ja meni.")[1]
        assert [(t.text, t.phonemes) for t in tokens][2] == ("–", "\u2014")

    def test_nothing_said_is_no_tokens(self, g2p):
        assert g2p("–") == ("", [])


def test_litres_as_l_and_a_staircase_l():
    check("Ostin 1,5 L maitoa.", "Ostin yksi pilkku viisi litraa maitoa.")
    check("Kotikatu 5 L 12", "Kotikatu viisi L kaksitoista")


@pytest.mark.parametrize("text, expected", [
    ("Se maksaa 12,50 €.", "Se maksaa kaksitoista euroa viisikymmentä senttiä."),
    ("Se maksaa 1,01 €.", "Se maksaa yksi euro yksi sentti."),  # each part's own number
    ("Se maksaa 0,50 €.", "Se maksaa viisikymmentä senttiä."),
    ("Se maksaa 12,00 €.", "Se maksaa kaksitoista euroa."),
    ("Maksoin 12,50 €:lla.", "Maksoin kahdellatoista eurolla viidelläkymmenellä sentillä."),  # both in the case
    ("Se maksaa 5,20 £.", "Se maksaa viisi puntaa kaksikymmentä penniä."),
    ("Se maksaa 12,5 €.", "Se maksaa kaksitoista pilkku viisi euroa."),  # one decimal: no price in cents
])
def test_a_price_is_read_as_units_and_subunits(text, expected):
    check(text, expected)


class TestForeignSpellings:
    @pytest.mark.parametrize("text, expected", [
        ("Söimme chiliä.", "Söimme tšiliä."),  # ch at the start of a word
        ("Söimme nachoja.", "Söimme natšoja."),  # and inside one
        ("Matka Chiapasiin.", "Matka Tšiapasiin."),  # a capital kept
        ("Ostin hatchbackin.", "Ostin hatšbackin."),  # tch, one sound, not t and tš
        ("Söimme gnocchia.", "Söimme gnokkia."),  # cch
        ("Se on kitschiä.", "Se on kitšiä."),  # sch
        ("Christer tuli.", "Krister tuli."),  # chr
        ("Se on biotech-yritys.", "Se on biotek-yritys."),  # tech
        ("Matka Guineaan.", "Matka Gineaan."),  # gui
    ])
    def test_spelling(self, text, expected):
        check(text, expected)

    def test_an_acronym_is_still_spelled(self):
        assert "see-hoo-äf" in normalize_text_fi("Se maksettiin CHF:nä.")

    def test_an_acronym_read_as_a_word_keeps_its_letters(self):
        check("GUI-ohjelmointi on hauskaa.", "gui-ohjelmointi on hauskaa.")  # not *gi*, as *Guinea* is

    def test_finnish_text_is_untouched(self):
        text = "Ahvenanmaan kauniissa saaristossa kesä on lyhyt mutta valoisa."
        check(text, text)


class TestSaidAfterEspeak:
    def test_a_final_h_is_x(self, g2p):
        assert g2p("Huoh, taas maanantai.")[0].startswith("hˈuox,")
        assert g2p("Pah.")[0] == "pˈax."

    def test_an_h_inside_a_word_is_kept(self, g2p):
        phonemes = g2p("Ahvenanmaa on kaunis.")[0]
        assert "x" not in phonemes and "h" in phonemes, phonemes

    def test_espeaks_gemination_h_is_not_a_final_h(self, g2p):
        assert "mˈilleh hæn" in g2p.espeak("Tiedätkö, mille hän nauroi?")[0], "espeak no longer writes it so"
        assert "mˈilleh hæn" in g2p("Tiedätkö, mille hän nauroi?")[0], g2p("Tiedätkö, mille hän nauroi?")[0]

    def test_the_tokens_have_it_too(self, g2p):
        _, tokens = g2p("Huoh, taas maanantai.")
        assert tokens[0].phonemes.startswith("hˈuox"), tokens[0]

    @pytest.mark.parametrize("text, said", [
        ("Pah, en usko sitä.", "ˈen ˈusko"),
        ("Ei se mitään.", "ˈei se"),
        ("Te ette tiedä.", "ˈetːe tˈiedæ"),  # espeak gave it a secondary stress
    ])
    def test_the_negation_verb_is_stressed(self, g2p, text, said):
        phonemes = g2p(text)[0]
        assert said in phonemes, phonemes

    def test_a_secondary_stress_on_it_is_made_primary(self, g2p):
        assert g2p.espeak("Emme tienneet.")[0].startswith("ˌemme"), "espeak no longer gives emme a secondary stress"
        assert g2p("Emme tienneet.")[0].startswith("ˈemme "), g2p("Emme tienneet.")[0]


class TestGemination:
    @pytest.mark.parametrize("text, said", [
        ("En usko sitä.", "ˈusko sːˈitæ"),  # after a connegative
        ("Älä tee sitä.", "tˈeː sːˈitæ"),  # after the connegative, not after *älä*
        ("Huone kylmeni.", "hˈuone kːˈylmenɪ"),  # after a nominal of class 48
        ("Olohuone kylmeni.", "kːˈylmenɪ"),  # a compound of one, not in the table
        ("Askare kesti.", "kːˈestɪ"),  # class 49
        ("Tule tänne kotiin.", "tːˈænne kːˈotɪːn"),  # an indeclinable in -nne
        ("Kävin lähelle kotia.", "lˈæhelle kːˈotɪa"),  # in -lle
    ])
    def test_the_next_consonant_is_long(self, g2p, text, said):
        assert said in g2p(text)[0], g2p(text)[0]

    @pytest.mark.parametrize("text, said", [
        ("Älä tee sitä.", "ˈælæ tˈeː"),  # *älä* itself does not geminate
        ("Sinä tulet tänne.", "tˈulet tˈænne"),  # an indicative, not an imperative
        ("He eivät tienneet sitä.", "tˈienneːt sˈitæ"),  # a past participle, not a connegative
        ("Huone, kylmeni.", "kˈylmenɪ"),  # not across a pause
        ("Nalle kävi.", "nˈalle kˈævɪ"),  # a nominal in -e of another class
        ("Viime kesänä.", "vˈiːme kˈesænæ"),  # an adjective in -e, by ear
    ])
    def test_the_next_consonant_is_not_long(self, g2p, text, said):
        assert said in g2p(text)[0], g2p(text)[0]

    def test_espeaks_own_gemination_is_not_doubled(self, g2p):
        assert g2p.espeak("Tule tänne!")[0].count("tː") == 1, "espeak no longer geminates after tule"
        assert g2p("Tule tänne!")[0] == "tˈule tːˈænne!"

    def test_espeaks_gemination_on_the_word_before_is_not_doubled(self, g2p):
        assert g2p.espeak("Tule lähelle.")[0].startswith("tˈulel lˈæhelle"), "espeak no longer writes it so"
        assert g2p("Tule lähelle.")[0] == "tˈulel lˈæhelle."

    def test_a_word_the_table_says_does_not_geminate_overrides_espeak(self, g2p):
        assert "kːˈypsyi" in g2p.espeak("Penne kypsyi.")[0], "espeak no longer geminates after penne"
        assert "pˈenne kˈypsyi" in g2p("Penne kypsyi.")[0], g2p("Penne kypsyi.")[0]

    @pytest.mark.parametrize("text, expected", [
        ("Huonepa olikin valmiina.", "Huoneppa olikin valmiina."),
        ("Huonekin oli valmis.", "Huonekkin oli valmis."),
        ("Huonehan oli kiva.", "Huonehhan oli kiva."),
        ("Askarekin odotti.", "Askarekkin odotti."),
        ("Kansantiedekin kiinnosti.", "Kansantiedekkin kiinnosti."),
        ("Vaatekin oli uusi.", "Vaatekkin oli uusi."),
        ("Kysehän oli tästä.", "Kysehhän oli tästä."),  # by ear, no ending covering it  # Kotus spells it non-standard, class 100
        ("Pennekin kypsyi.", "Pennekin kypsyi."),  # not a word that geminates
    ])
    def test_a_clitics_consonant_is_doubled(self, text, expected):
        check(text, expected)


class TestAllativeGemination:
    @pytest.mark.parametrize("text, said", [
        ("Menin rannalle kävellen.", "rˈannalle kːˈævellen"),  # an allative
        ("En tiedä, mille kaikelle hän nauroi.", "mˈille kːˈaikelle"),  # a pronoun's, though *Mille* is a name too
        ("Mille kaikelle he nauroivat?", "mˈille kːˈaikelle"),  # capitalized, but at the start of a sentence
    ])
    def test_an_allative_geminates(self, g2p, text, said):
        assert said in g2p(text)[0], g2p(text)[0]

    @pytest.mark.parametrize("text, said", [
        ("Ville tuli kotiin.", "vˈille tˈulɪ"),  # a first name, a nominative
        ("Aki-Ville tuli.", "tˈulɪ"),  # the last part of a hyphenated one
        ("Isabelle tuli.", "ˈisabˌelle tˈulɪ"),  # a foreign one, where espeak geminated
        ("Kysyin, ja Mille vastasi.", "mˈille vˈastasɪ"),  # capitalized in the middle of a sentence: the name
        ("Kellokalle soi.", "kˈellokˌalle sˈoi"),  # a nominative in -lle from Kotus, espeak's own form undone
    ])
    def test_a_nominative_in_lle_does_not(self, g2p, text, said):
        assert said in g2p(text)[0], g2p(text)[0]

    def test_espeak_geminated_the_nominatives(self, g2p):
        # Else the two tests above could pass with no override at all.
        assert "tːˈulɪ" in g2p.espeak("Isabelle tuli.")[0]
        assert "kˈellokˌalles" in g2p.espeak("Kellokalle soi.")[0]

    def test_a_compound_of_an_allative_adverb_geminates(self):
        from misaki.fi import _GEMINATION
        assert "hyökkäyskannalle" not in _GEMINATION  # *kannalle*, not *nalle*, is the word it ends in

    @pytest.mark.parametrize("text, expected", [
        ("Rannallekin tuli väkeä.", "Rannallekkin tuli väkeä."),
        ("Villekin tuli.", "Villekin tuli."),
    ])
    def test_before_a_clitic(self, text, expected):
        check(text, expected)


class TestNames:
    @pytest.mark.parametrize("text, expected", [
        ("Route 66 kulkee Chicagosta.", "Ruut kuusi kuusi kulkee Tšikagosta."),  # a row of two words, before the numbers
        ("Asun Norwichissa.", "Asun Noritšissä."),  # harmony by the table, against the rule
        ("Asun Gloucesterissa.", "Asun Glosterissa."),  # by the reading's last vowel not e or i: o
        ("Asun Leicesterissa.", "Asun Lesterissä."),  # none such: front, whatever the writing
        ("Asun Oaklandissa.", "Asun Oukländissä."),  # ä, which the writing does not have
        ("Hän harkitsi iMacia.", "Hän harkitsi aimäkkiä."),  # the strong grade, the syllable after i open
        ("Versio iMacille.", "Versio aimäkille."),  # the weak, closed
        ("Söimme ketchupia.", "Söimme ketšuppia."),
        ("Ostin iPhonen.", "Ostin aifounin."),  # a silent e written, a consonant said: a linking i
        ("iPhoneen tuli päivitys.", "aifouniin tuli päivitys."),  # and an illative in -iin
        ("Mario keräsi 1UP-sienen.", "Mario keräsi wan ap sienen."),  # a row in capitals; a reading of two words
        ("Chicagon-matka oli pitkä.", "Tšikagon-matka oli pitkä."),  # of one word, the hyphen kept
        ("Mario keräsi 3UP:n.", "Mario keräsi thrii apin."),  # after a colon, a consonant takes a linking i
        ("3UPia ei löytynyt.", "thrii appia ei löytynyt."),  # an override's strong stem
        ("Millainen heidän line-upinsa on?", "Millainen heidän lain appinsa on?"),  # a possessive: the strong grade
        ("Asun Chicagossani.", "Asun Tšikagossani."),  # a possessive after a case ending
        ("Asuimme Bournemouthissa.", "Asuimme Bournemöthissä."),  # -mouth by rule, its ending front, as -möth's ö takes
        ("Planckin vakio.", "Plankin vakio."),
        ("Nyt on 1P:n vuoro.", "Nyt on ykköspelaajan vuoro."),  # an ending after a colon
    ])
    def test_a_name_and_its_ending(self, text, expected):
        check(text, expected)

    @pytest.mark.parametrize("text", ["Bathroom on englantia.", "GUI-ohjelmointi on hauskaa."])
    def test_not_a_name(self, text):
        assert "baath" not in normalize_text_fi(text).lower() and "gi-" not in normalize_text_fi(text)

    def test_an_override_gives_its_phonemes(self, g2p):
        phonemes = g2p("Route 66 kulkee Chicagosta Arizonan kautta Los Angelesiin.")[0]
        assert "rˈuːt kˈuːsɪ kˈuːsɪ" in phonemes and "tʃˈikaɡ" in phonemes, phonemes
        assert "ˈarɪzˌonaŋ" in phonemes, phonemes  # z, which no respelling reaches: espeak would say ts
        assert "dʒ" in phonemes, phonemes  # Los Angeles, *ändželes*
        assert g2p("Bath on kaunis.")[0].startswith("bˈaːθ "), g2p("Bath on kaunis.")[0]
        # Of a reading of two words, the first's phonemes; the second read as written, its ending after it.
        assert "θrˈiː ˈap kˈuːn" in g2p("Mario keräsi 3UP-kuun.")[0], g2p("Mario keräsi 3UP-kuun.")[0]

    def test_every_override_lines_up_with_espeak(self, g2p):
        """Each override row, in ten case forms, has its phonemes in the result: espeak's reading of the whole word
        begins with its reading of the stem, or the stem's last sound is assimilated (*Kazakstankin*)."""
        from misaki.fi import _NAMES
        failed = []
        for name, (_, _, _, maybe_phonemes) in _NAMES.items():
            if not maybe_phonemes:
                continue
            for ending in ["", "n", "ssa", "sta", "lla", "lle", "a", "na", "ksi", "kin"]:
                if name[-1] not in "aeiouyäö" and ending and ending[0] not in "aeiouyäö" and ending != "kin":
                    ending = "i" + ending
                said = g2p(f"Puhuimme {name}{ending} tänään.")[0].replace("ˈ", "").replace("ˌ", "")
                for word in maybe_phonemes.replace("ˈ", "").replace("ˌ", "").split():  # each of a row of more words
                    if word[:-1] not in said:
                        failed.append((name + ending, said))
        assert not failed, failed


def test_the_name_tables_are_well_formed():
    import csv
    import importlib.resources
    from misaki import data
    seen = set()
    for table in ("fi_names.tsv", "fi_overrides.tsv"):
        with (importlib.resources.files(data) / table).open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f, delimiter="\t"))
        names = [r["name"] for r in rows]
        assert names == sorted(names, key=str.lower), f"{table} is not in alphabetical order"
        assert all(r["reading"] for r in rows), f"{table} has a row with no reading"
        assert all(r["harmony"] in ("", "front", "back") for r in rows), table
        duplicates = seen & {n.lower() for n in names}
        assert not duplicates and len(names) == len({n.lower() for n in names}), duplicates
        seen |= {n.lower() for n in names}
