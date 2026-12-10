"""Batch Hindi voice cloning with Chatterbox Multilingual (MIT). Run with the .venv-cb python.
Usage: clone.py <ref.wav> <lines.json> <out_prefix>   -> writes <out_prefix>_<i>.wav"""
import json, sys, torchaudio as ta
from chatterbox.mtl_tts import ChatterboxMultilingualTTS
m = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
for i, txt in enumerate(json.load(open(sys.argv[2]))):
    wav = m.generate(txt, language_id="hi", audio_prompt_path=sys.argv[1], exaggeration=0.5, cfg_weight=0.5)
    ta.save(f"{sys.argv[3]}_{i}.wav", wav, m.sr)
    print("ok", i, flush=True)
