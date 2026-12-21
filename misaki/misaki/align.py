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

The tokens' phonemes, each followed by a space where its whitespace is not empty, join back to the phoneme string the
G2P gives the model, character for character, which the timestamps depend on.
"""

import difflib
import re

from .token import MToken

__all__ = ["PUNCTUATION", "split_said", "tokens"]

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
