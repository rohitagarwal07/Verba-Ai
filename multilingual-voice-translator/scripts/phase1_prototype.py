#!/usr/bin/env python3
"""
Phase 1 — Offline Prototype: Hindi ↔ English Translation
File/audio-based testing without microphone.
Run: python phase1_prototype.py --audio input.wav --src hi --tgt en
"""

import argparse
import time
import torch
import whisper
import numpy as np
import soundfile as sf
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
from TTS.api import TTS


NLLB_LANG_CODES = {
    "en": "eng_Latn",
    "hi": "hin_Deva",
    "ta": "tam_Taml",
    "te": "tel_Telu",
    "bn": "ben_Beng",
    "es": "spa_Latn",
    "fr": "fra_Latn",
    "ar": "arb_Arab",
}

XTTS_LANG_CODES = {
    "en": "en", "hi": "hi", "ta": "ta",
    "te": "te", "bn": "bn", "es": "es",
    "fr": "fr", "ar": "ar",
}


def load_models(whisper_size="base", nllb_model="facebook/nllb-200-distilled-600M"):
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"[INFO] Using device: {device}")

    print("[1/3] Loading Whisper STT model...")
    stt = whisper.load_model(whisper_size, device=device)

    print("[2/3] Loading NLLB Translation model...")
    tokenizer = AutoTokenizer.from_pretrained(nllb_model)
    translator = AutoModelForSeq2SeqLM.from_pretrained(nllb_model).to(device)

    print("[3/3] Loading Coqui XTTS TTS model...")
    tts = TTS(model_name="tts_models/multilingual/multi-dataset/xtts_v2", progress_bar=False).to(device)

    print("[OK] All models loaded.\n")
    return stt, tokenizer, translator, tts, device


def transcribe(stt_model, audio_path, src_lang=None):
    print(f"[STT] Transcribing: {audio_path}")
    t = time.time()
    opts = {"task": "transcribe", "fp16": False}
    if src_lang:
        opts["language"] = src_lang
    result = stt_model.transcribe(audio_path, **opts)
    elapsed = round((time.time() - t) * 1000)
    text = result["text"].strip()
    lang = result.get("language", "unknown")
    print(f"      Detected language: {lang}")
    print(f"      Transcribed: {text}")
    print(f"      Time: {elapsed}ms")
    return text, lang


def translate(tokenizer, model, text, src_lang, tgt_lang, device):
    print(f"\n[TRANSLATE] {src_lang} → {tgt_lang}")
    t = time.time()
    src_flores = NLLB_LANG_CODES[src_lang]
    tgt_flores = NLLB_LANG_CODES[tgt_lang]
    tokenizer.src_lang = src_flores
    inputs = tokenizer(text, return_tensors="pt", padding=True, truncation=True).to(device)
    with torch.no_grad():
        tokens = model.generate(
            **inputs,
            forced_bos_token_id=tokenizer.lang_code_to_id[tgt_flores],
            max_length=512,
            num_beams=4,
        )
    translated = tokenizer.decode(tokens[0], skip_special_tokens=True)
    elapsed = round((time.time() - t) * 1000)
    print(f"      Translated: {translated}")
    print(f"      Time: {elapsed}ms")
    return translated


def synthesize(tts_model, text, lang, output_path="output.wav"):
    print(f"\n[TTS] Synthesizing speech in: {lang}")
    t = time.time()
    tts_model.tts_to_file(text=text, language=XTTS_LANG_CODES[lang], file_path=output_path)
    elapsed = round((time.time() - t) * 1000)
    print(f"      Saved to: {output_path}")
    print(f"      Time: {elapsed}ms")
    return output_path


def run_pipeline(audio_path, src_lang, tgt_lang, output_path="translated_output.wav",
                 whisper_size="base"):
    print("=" * 55)
    print("   VoxBridge — Phase 1 Offline Prototype")
    print("=" * 55)
    print(f"   Input  : {audio_path}")
    print(f"   {src_lang.upper()} → {tgt_lang.upper()}")
    print("=" * 55 + "\n")

    total_start = time.time()
    stt, tokenizer, translator, tts, device = load_models(whisper_size)

    # Step 1: Speech → Text
    original_text, detected_lang = transcribe(stt, audio_path, src_lang)

    # Step 2: Translate
    translated_text = translate(tokenizer, translator, original_text, detected_lang, tgt_lang, device)

    # Step 3: Text → Speech
    synthesize(tts, translated_text, tgt_lang, output_path)

    total = round((time.time() - total_start) * 1000)
    print("\n" + "=" * 55)
    print("   PIPELINE COMPLETE")
    print(f"   Original  : {original_text}")
    print(f"   Translated: {translated_text}")
    print(f"   Output    : {output_path}")
    print(f"   Total time: {total}ms")
    print("=" * 55)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="VoxBridge Phase 1 — Offline Translation Prototype")
    parser.add_argument("--audio", required=True, help="Path to input audio file (WAV/MP3)")
    parser.add_argument("--src", default="hi", help="Source language code (e.g. hi, en, ta)")
    parser.add_argument("--tgt", default="en", help="Target language code (e.g. en, hi, ta)")
    parser.add_argument("--output", default="translated_output.wav", help="Output WAV file path")
    parser.add_argument("--model", default="base", help="Whisper model size: tiny/base/small/medium/large")
    args = parser.parse_args()

    run_pipeline(args.audio, args.src, args.tgt, args.output, args.model)
