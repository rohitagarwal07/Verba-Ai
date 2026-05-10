#!/usr/bin/env python3
"""
Phase 2 — Real-Time Microphone Translation
Press SPACE to speak, release to translate. Press Q to quit.
Run: python phase2_realtime.py --src hi --tgt en
"""

import argparse
import io
import queue
import sys
import threading
import time

import numpy as np
import sounddevice as sd
import soundfile as sf
import torch
import whisper
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
from TTS.api import TTS

try:
    import keyboard
except ImportError:
    print("Install keyboard: pip install keyboard")
    sys.exit(1)

SAMPLE_RATE = 16000
CHUNK_DURATION = 0.5  # seconds per chunk

NLLB_LANG = {
    "en": "eng_Latn", "hi": "hin_Deva", "ta": "tam_Taml",
    "te": "tel_Telu", "bn": "ben_Beng", "es": "spa_Latn",
    "fr": "fra_Latn", "ar": "arb_Arab",
}


class RealTimeTranslator:
    def __init__(self, src_lang, tgt_lang, whisper_size="base"):
        self.src_lang = src_lang
        self.tgt_lang = tgt_lang
        self.recording = False
        self.audio_buffer = []
        self.device = "cuda" if torch.cuda.is_available() else "cpu"

        print("[INFO] Loading models…")
        self.stt = whisper.load_model(whisper_size, device=self.device)
        nllb = "facebook/nllb-200-distilled-600M"
        self.tokenizer = AutoTokenizer.from_pretrained(nllb)
        self.translator = AutoModelForSeq2SeqLM.from_pretrained(nllb).to(self.device)
        self.tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2", progress_bar=False).to(self.device)
        print("[OK] Ready!\n")
        print(f"     Source : {src_lang.upper()}")
        print(f"     Target : {tgt_lang.upper()}")
        print("\n  Hold [SPACE] to record, release to translate. [Q] to quit.\n")

    def record_audio(self, indata, frames, t, status):
        if self.recording:
            self.audio_buffer.extend(indata[:, 0].tolist())

    def translate_text(self, text):
        src_flores = NLLB_LANG[self.src_lang]
        tgt_flores = NLLB_LANG[self.tgt_lang]
        self.tokenizer.src_lang = src_flores
        inputs = self.tokenizer(text, return_tensors="pt", truncation=True).to(self.device)
        with torch.no_grad():
            tokens = self.translator.generate(
                **inputs,
                forced_bos_token_id=self.tokenizer.lang_code_to_id[tgt_flores],
                max_length=512, num_beams=4,
            )
        return self.tokenizer.decode(tokens[0], skip_special_tokens=True)

    def process(self):
        if not self.audio_buffer:
            return
        audio = np.array(self.audio_buffer, dtype=np.float32)
        self.audio_buffer = []

        print("\n[STT] Transcribing…")
        t0 = time.time()
        result = self.stt.transcribe(audio, language=self.src_lang, fp16=False)
        text = result["text"].strip()
        if not text:
            print("  (No speech detected)")
            return
        print(f"  You said: {text}  ({round((time.time()-t0)*1000)}ms)")

        print("[TR]  Translating…")
        t0 = time.time()
        translated = self.translate_text(text)
        print(f"  Translated: {translated}  ({round((time.time()-t0)*1000)}ms)")

        print("[TTS] Synthesizing…")
        t0 = time.time()
        buf = io.BytesIO()
        wav = self.tts.tts(text=translated, language=self.tgt_lang)
        sr = self.tts.synthesizer.output_sample_rate
        sf.write(buf, np.array(wav), sr, format="WAV")
        buf.seek(0)
        data, _ = sf.read(buf)
        sd.play(data, sr)
        sd.wait()
        print(f"  Done. ({round((time.time()-t0)*1000)}ms)\n")
        print("  Hold [SPACE] to speak again.")

    def run(self):
        with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, callback=self.record_audio):
            while True:
                if keyboard.is_pressed("space") and not self.recording:
                    self.recording = True
                    self.audio_buffer = []
                    print("  🔴 Recording… (release SPACE to translate)")
                elif not keyboard.is_pressed("space") and self.recording:
                    self.recording = False
                    print("  ⏹ Processing…")
                    self.process()
                elif keyboard.is_pressed("q"):
                    print("\n  Goodbye!")
                    break
                time.sleep(0.05)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--src", default="hi", help="Source language (e.g. hi)")
    parser.add_argument("--tgt", default="en", help="Target language (e.g. en)")
    parser.add_argument("--model", default="base", help="Whisper model size")
    args = parser.parse_args()
    RealTimeTranslator(args.src, args.tgt, args.model).run()
