# Deferred TODOs

Work noticed and deliberately put off: each item says what it is, what it would cost where that is known, and what
blocks it.

<!-- New items go below this line. -->

## Swedish

*Cluster: languages · Cost: L · Gate: a dataset with suitable terms; after v1 · Filed: 2026-12-21*

A Swedish model, by the Finnish recipe: espeak's Swedish for G2P, fine-tuned from Kokoro-82M on open data (Common
Voice has Swedish; its validated hours and the release's terms are not yet checked). The hard part is the pitch accent
(accent 1 against accent 2, *anden* "the duck" against *anden* "the spirit"), which espeak marks only roughly.

The fallback, if the accent will not come out right, is Finland Swedish (*finlandssvenska*, `sv-FI`), which has no
tonal word accent. It would be useful in its own right: Swedish is Finland's second official language.

## kokoro's CustomSTFT differs from torch.stft

*Cluster: kokoro · Cost: ? · Gate: none · Filed: 2026-12-19*

Two of kokoro's own tests fail, upstream as well as here, under torch 2.11 and 2.16 alike:
`test_stft_reconstruction` (CustomSTFT's output differs from `torch.stft` beyond `rtol=1e-3, atol=1e-3`) and
`test_different_window_sizes` (window sizes 1024 and 2048 return 15872 samples for 16000 in; 512 returns all
16000). CustomSTFT is the path Kokoro uses for ONNX export (`disable_complex=True`); ordinary inference uses
TorchSTFT. Both tests are marked `xfail(strict=True)`, so a fix shows as their passing. Whether the fault is in CustomSTFT or in the tests' tolerances
is not known.

## German: money with "Euro" spelled out

*Cluster: misaki · Cost: S · Gate: none · Filed: 2026-12-19*

misaki's German normalizer reads an amount as money only with the € sign: "1000,50 €" becomes *eintausend Euro und
fünfzig Cent*, but "3,50 Euro" becomes *drei Komma fünf null Euro* (measured 2026-12-19).

## German with Kokoro's own voices

*Cluster: languages · Cost: S to evaluate · Gate: none · Filed: 2026-12-19*

German has two voices, kikiri-tts's `df_victoria` and `dm_martin`, each a single-speaker model of its own. Finnish
works differently: one model speaks with every one of Kokoro's 54 voicepacks. Whether German can do the same is
untested, through either of two models: base Kokoro with espeak's German phonemes (no new model, but its acoustics were
learned from English), or kikiri-tts's German Stage 1 base with Kokoro's voicepacks (German acoustics, but Stage 1
only, its prosody not trained for German). A first look is a short listening set, a few voices through each model on
a few German sentences.

kikiri-tts's 51-speaker German base does not by itself give 51 voices: it ships one voicepack, Victoria's, and its
speakers exist only in its training data, a synthetic dataset.
