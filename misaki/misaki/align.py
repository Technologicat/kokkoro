"""Word tokens for a G2P that normalizes its text before phonemizing it: each token is a stretch of the text as
written, with the phonemes of what is said for it.

The normalizer rewrites the text (`12 €` becomes *kaksitoista euroa*), so a token's text and its phonemes come from
two different strings, and `tokens` pairs them:

- **Words the normalizer left alone pair one to one**, found by a diff of the written words against the normalized
  ones.
- **Each stretch it rewrote is one token**, its text as written and its phonemes those of all the words written for
  it. Two rewritten words with nothing unchanged between them are one stretch (`Esim. EU:n`), since the diff cannot
  tell which wrote what.
- **Punctuation at a token's edge is a token of its own** when the phonemes carry the same mark, as English's tokens
  have it, so that the pipeline can chunk long text at sentence ends.

For a language written without spaces between words (Japanese), `tokens_by_characters` pairs them by character instead.

The tokens' phonemes, each followed by a space where its whitespace is not empty, join back to the phoneme string the
G2P gives the model, character for character, which the timestamps depend on.
"""

import difflib
import re

from .token import MToken

__all__ = ["PUNCTUATION", "split_said", "tokens", "tokens_by_characters"]

# The marks phonemizer keeps in espeak's output (its default `Punctuation` marks), so that one written at a word's
# edge stands at the edge of its phonemes too.
PUNCTUATION = ';:,.!?¡¿—…"«»“”(){}[]'

_WORD_RE = re.compile(r"\S+")


def split_said(said, counts, recount):
    """espeak's words for a text, `said`, cut into a list per word of the text, or `None` if they cannot be.

    `counts[k]` is how many words espeak is expected to write for the text's word `k`. Where their total disagrees with
    `said` (a dash espeak drops, digits it reads as several words), `recount(k)` gives how many it writes for word `k`
    phonemized alone.
    """
    if sum(counts) != len(said):
        counts = [recount(k) for k in range(len(counts))]
        if sum(counts) != len(said):
            return None
    out, k = [], 0
    for count in counts:
        out.append(said[k:k + count])
        k += count
    return out


def tokens(source, words, phonemes):
    """The tokens of `source`, the text as written.

    `words` are the words of the normalized text, cleaned of any marks the G2P uses inside, so that a word the
    normalizer left alone equals the written one. `phonemes[k]` is what is said for `words[k]`: espeak's words for it,
    joined by spaces, or `''` for a word that is not said (a dash espeak drops).
    """
    spans = [(m.start(), m.end()) for m in _WORD_RE.finditer(source)]
    written = [source[a:b] for a, b in spans]
    # Each group: (first written word, past the last one), (first normalized word, past the last one).
    groups = []
    matcher = difflib.SequenceMatcher(None, written, list(words), autojunk=False)
    for op, a1, a2, b1, b2 in matcher.get_opcodes():
        if op == "equal":
            groups += [((a, a + 1), (b, b + 1)) for a, b in zip(range(a1, a2), range(b1, b2))]
        else:
            groups.append(((a1, a2), (b1, b2)))
    said = [" ".join(p for p in phonemes[b1:b2] if p) for _, (b1, b2) in groups]
    # A group with no written words, or nothing said, joins the one before it (the first, the one after it): a token
    # needs both a text to match a subtitle against and a time to be said in.
    def lacking(group):
        (a1, a2), ps = group
        return a1 == a2 or not ps

    def joined(first, second):
        ((a1, _), ps1), ((_, a2), ps2) = first, second
        return (a1, a2), " ".join(p for p in (ps1, ps2) if p)

    merged = []
    for group in zip((a for a, _ in groups), said):
        if merged and lacking(group):
            merged[-1] = joined(merged[-1], group)
        else:
            merged.append(group)
    if len(merged) > 1 and lacking(merged[0]):
        merged[:2] = [joined(merged[0], merged[1])]
    out = []
    for k, ((a1, a2), ps) in enumerate(merged):
        if a1 == a2:  # nothing written at all; only possible when there is no other group
            continue
        start, end = spans[a1][0], spans[a2 - 1][1]
        whitespace = " " if k + 1 < len(merged) else ""
        out += _split_punctuation(source[start:end], ps, whitespace)
    return out


def _split_punctuation(text, phonemes, whitespace):
    """The token of `text` said as `phonemes`, with the punctuation the two share at their edges split off into
    tokens of its own, a mark each."""
    if not phonemes:
        return [MToken(text=text, tag="", whitespace=whitespace, phonemes=phonemes)]
    lead = 0
    while (lead < min(len(text), len(phonemes)) - 1 and text[lead] == phonemes[lead]
           and text[lead] in PUNCTUATION):
        lead += 1
    trail = 0
    while (trail < min(len(text), len(phonemes)) - lead - 1 and text[-1 - trail] == phonemes[-1 - trail]
           and text[-1 - trail] in PUNCTUATION):
        trail += 1
    out = [MToken(text=c, tag="PUNCT", whitespace="", phonemes=c) for c in text[:lead]]
    out.append(MToken(text=text[lead:len(text) - trail], tag="", whitespace="" if trail else whitespace,
                      phonemes=phonemes[lead:len(phonemes) - trail]))
    marks = text[len(text) - trail:]
    out += [MToken(text=c, tag="PUNCT", whitespace=whitespace if k == len(marks) - 1 else "", phonemes=c)
            for k, c in enumerate(marks)]
    return out


def tokens_by_characters(source, normalized, words):
    """The tokens of `source`, the text as written, for a language written without spaces between words (Japanese), or
    `None` if the words cannot be found in `normalized`.

    `normalized` is the text as the G2P normalized it, and `words` its words in order, each `(word, phonemes)`: the
    phonemes end in a space where the phoneme string has one after the word, and are empty for a word not said.

    A token's whitespace is that of its phonemes, there being none in the text: so the pipeline's `graphemes`, which
    joins the tokens' texts by their whitespace, has spaces between words that the text does not. Each token's text is
    exact.
    """
    spans, cursor = [], 0
    for word, _ in words:
        # In order, the tokenizer having skipped any whitespace between them; and whitespace may stand inside a word
        # the tokenizer joined from two (cutlet's dictionary words: に and じ as にじ).
        m = re.compile(r"\s*".join(map(re.escape, word))).search(normalized, cursor)
        if m is None:
            return None
        spans.append(m.span())
        cursor = m.end()
    # Each normalized character's place in the text as written: itself where the two agree, else the whole stretch
    # rewritten (a number's reading in kana for its digits and counter).
    where = [None] * len(normalized)
    for op, a1, a2, b1, b2 in _merged(difflib.SequenceMatcher(None, source, normalized, autojunk=False).get_opcodes()):
        for b in range(b1, b2):
            where[b] = (a1 + b - b1, a1 + b - b1 + 1) if op == "equal" else (a1, a2)
    # Words whose places overlap are one token ("12時" read as じゅー に じ), and a word not said joins the one before.
    groups = []  # [start, end, phonemes]
    for (b1, b2), (_, ps) in zip(spans, words):
        a1 = min((where[b][0] for b in range(b1, b2)), default=None)
        a2 = max((where[b][1] for b in range(b1, b2)), default=None)
        if groups and (a1 is None or a1 < groups[-1][1] or a1 == a2 or not ps.strip()):
            groups[-1][1] = max(groups[-1][1], a2 if a2 is not None else 0)
            groups[-1][2] += ps
        else:
            groups.append([a1 if a1 is not None else 0, a2 if a2 is not None else 0, ps])
    if len(groups) > 1 and not groups[0][2].strip():
        groups[1] = [groups[0][0], groups[1][1], groups[0][2] + groups[1][2]]
        del groups[0]
    out = []
    for k, (start, _, ps) in enumerate(groups):
        # The text up to the next token's, so that every character written belongs to some token.
        end = groups[k + 1][0] if k + 1 < len(groups) else len(source)
        start = 0 if k == 0 else start
        text = source[start:end].strip()
        whitespace = " " if ps.endswith(" ") else ""
        if not text and out:  # nothing written for it: said with the token before
            before = out[-1]
            before.phonemes += before.whitespace + ps.rstrip(" ")
            before.whitespace = whitespace
            continue
        out.append(MToken(text=text, tag="", whitespace=whitespace, phonemes=ps.rstrip(" ")))
    return out


# TODO: a heuristic, and only for the shortest coincidence. Two characters of a reading that happen to equal two
# written after the number would still pair with them. The exact way is for the number reader (`read_numbers_ja`) to
# say which stretch of the text each reading replaced, so that no diff is needed for those.
def _merged(opcodes):
    """`opcodes` with each match of a single character between two changes taken into the change around it: a kana of
    a number's reading matched to the same kana written after the number (the reading of 2, に, to the particle に)
    would give the particle the number's place."""
    out = list(opcodes)
    k = 1
    while k < len(out) - 1:
        before, (op, a1, a2, _, _), after = out[k - 1], out[k], out[k + 1]
        if op == "equal" and a2 - a1 == 1 and before[0] != "equal" and after[0] != "equal":
            out[k - 1:k + 2] = [("replace", before[1], after[2], before[3], after[4])]
            k = max(k - 1, 1)
        else:
            k += 1
    return out
