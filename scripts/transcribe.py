#!/usr/bin/env python3
"""Transcribe a 16kHz mono WAV file using GigaAM v4 E2E RNN-T via onnx-asr."""

import argparse
import json
import sys
import time
from pathlib import Path

import onnx_asr


def fmt_ts(seconds: float) -> str:
    total = max(0.0, seconds)
    h = int(total // 3600)
    m = int((total % 3600) // 60)
    s = total % 60
    return f"{h:02d}:{m:02d}:{s:05.2f}"


def main() -> None:
    parser = argparse.ArgumentParser(description="Local Russian ASR transcription via onnx-asr.")
    parser.add_argument("--wav", required=True, help="Path to 16kHz mono 16-bit PCM WAV file.")
    parser.add_argument("--out", required=True, help="Output JSONL path for segments.")
    parser.add_argument("--model", default="gigaam-v4-e2e-rnnt", help="onnx-asr model name.")
    parser.add_argument("--vad", default="gigaam-vad", help="onnx-asr VAD model name.")
    parser.add_argument("--batch-size", type=int, default=2, help="ASR batch size (default: 2).")
    parser.add_argument("--min-speech-ms", type=int, default=250)
    parser.add_argument("--max-speech-s", type=float, default=24.0)
    parser.add_argument("--min-silence-ms", type=int, default=350)
    parser.add_argument("--speech-pad-ms", type=int, default=150)
    parser.add_argument("--log-every", type=int, default=25)
    args = parser.parse_args()

    wav_path = Path(args.wav).resolve()
    out_jsonl = Path(args.out).resolve()
    out_jsonl.parent.mkdir(parents=True, exist_ok=True)

    if not wav_path.exists():
        raise FileNotFoundError(f"Audio file not found: {wav_path}")

    print(f"Loading {args.model} and {args.vad}...", flush=True)
    t0 = time.time()
    model = onnx_asr.load_model(args.model)
    vad = onnx_asr.load_vad(args.vad)
    print(f"Models loaded in {time.time() - t0:.1f}s", flush=True)

    asr = model.with_vad(
        vad,
        min_speech_duration_ms=args.min_speech_ms,
        max_speech_duration_s=args.max_speech_s,
        min_silence_duration_ms=args.min_silence_ms,
        speech_pad_ms=args.speech_pad_ms,
    )

    print(f"Starting transcription of {wav_path.name}...", flush=True)
    start_time = time.time()
    count = 0
    total_chars = 0

    with out_jsonl.open("w", encoding="utf-8") as f:
        for seg in asr.recognize(str(wav_path), batch_size=args.batch_size):
            text = (seg.text or "").strip()
            rec = {
                "index": count,
                "start": round(float(seg.start), 3),
                "end": round(float(seg.end), 3),
                "text": text,
            }
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            count += 1
            total_chars += len(text)
            if count == 1 or count % args.log_every == 0:
                elapsed = time.time() - start_time
                rtf = elapsed / max(rec["end"], 0.001)
                print(
                    f"[{count:4d}] {fmt_ts(rec['start'])} -> {fmt_ts(rec['end'])} "
                    f"(elapsed {elapsed:.1f}s, RTF={rtf:.3f}) | {text[:80]}",
                    flush=True,
                )

    elapsed = time.time() - start_time
    print(f"DONE: {count} segments, {total_chars} chars in {elapsed:.1f}s -> {out_jsonl}", flush=True)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
