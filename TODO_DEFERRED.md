# Deferred TODOs

Work noticed and deliberately put off: each item says what it is, what it would cost where that is known, and what
blocks it.

<!-- New items go below this line. -->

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
