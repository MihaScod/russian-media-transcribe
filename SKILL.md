---
name: russian-media-transcribe
description: >-
  High-quality free local transcription pipeline for Russian audio and video
  from a URL (Rutube, YouTube, VK, etc.) or a local media file using GigaAM v4
  E2E RNN-T (onnx-asr + gigaam-vad), with QA verification and export to
  transcript.md, transcript.txt, transcript.srt, and styled transcript.docx.
  Use whenever the user asks to transcribe a Russian video, podcast, lecture,
  interview, or audiobook link or local file.
---

# Russian Media Transcribe

Reusable, model-agnostic pipeline for accurate, **free, local** transcription of Russian speech (lectures, interviews, podcasts, audiobooks, videos) from either:
- a **URL** (Rutube, YouTube, VK, etc. via `yt-dlp`), or
- a **local media file** (`.mp4`, `.mkv`, `.mov`, `.mp3`, `.m4a`, `.wav`, `.ogg`, etc.).

Produces four clean outputs in the target output directory:
- `transcript.md` — structured Markdown with metadata, TOC, chapter headings, and timestamped paragraphs.
- `transcript.txt` — clean plain text grouped by chapters and paragraphs.
- `transcript.srt` — monotonic timecoded subtitles.
- `transcript.docx` — styled Microsoft Word document (title, metadata, contents, chapter headings, timestamps, readable typography).

---

## Bundled Scripts

All scripts live next to this `SKILL.md` in `scripts/`:
- `scripts/transcribe.py` — runs `GigaAM v4 E2E RNN-T` + `gigaam-vad` on a 16 kHz mono WAV and writes incremental `raw_segments.jsonl`.
- `scripts/inspect_transcript.py` — dumps numbered `raw_lines.txt` and prints diagnostics (empty segments, silence gaps, Latin/foreign fragments, chapter-heading candidates).
- `scripts/build_outputs.py` — applies optional `corrections.json` and `chapters.json`, then exports `.md`, `.txt`, `.srt`, and `.docx` (also supports `--from-md` to convert any existing `transcript.md` directly to `.docx`).

---

## Environment Setup (One-Time)

Use a dedicated Python 3.10–3.13 virtual environment for `onnx-asr` (do **not** pollute the user's project `.venv`). Check in order:
1. `%USERPROFILE%\.cache\russian-media-transcribe\asr_venv`
2. Any existing `asr_venv` from previous runs if already present.

If missing, create it once:
```powershell
py -3.13 -m venv "$env:USERPROFILE\.cache\russian-media-transcribe\asr_venv"
& "$env:USERPROFILE\.cache\russian-media-transcribe\asr_venv\Scripts\python.exe" -m pip install "onnx-asr[cpu,hub]"
```

For DOCX export, `build_outputs.py` uses `python-docx` (checked in global Python first if not installed inside `asr_venv`):
```powershell
pip install python-docx
```

Verify prerequisites: `ffmpeg`, `ffprobe`, and (for URLs) `yt-dlp`.

---

## Pipeline Steps

Work inside a clean temporary directory (e.g. `<scratch>`), never polluting the user's project root with `.mp4`/`.wav` files.

### 1. Inspect Source & Acquire Audio

**If the input is a URL:**
1. Fetch metadata (title, duration, description, timestamps/chapters, formats) with `yt-dlp --dump-json --no-playlist "<URL>"`.
2. Choose the **smallest video format that retains clean audio** (e.g., on Rutube `default-209-0` or `default-141-0` — audio is usually identical `aac 128 kbps` across qualities). Download concurrently with `-N 16`:
   ```powershell
   yt-dlp --no-playlist -N 16 -f "<smallest-format-id>" -o "<scratch>\media.%(ext)s" "<URL>"
   ```

**If the input is a local file:**
Inspect its duration and audio stream with `ffprobe`:
```powershell
ffprobe -v error -show_entries format=duration -show_entries stream=codec_name,sample_rate,channels,bit_rate "<INPUT_FILE>"
```

### 2. Convert to 16 kHz Mono 16-bit PCM WAV

```powershell
ffmpeg -y -i "<MEDIA_FILE>" -vn -ac 1 -ar 16000 -c:a pcm_s16le "<scratch>\audio_16k.wav" -loglevel error
```

### 3. Run Local Transcription (GigaAM v4 E2E RNN-T)

Expected speed on a modern CPU (e.g. Ryzen 7 8845HS, no NVIDIA GPU): **RTF ~0.04–0.05 (~20–25× faster than real time)**.
- ~1.5 hours audio ≈ 4–5 minutes.
- ~2.8 hours audio ≈ 7–8 minutes.
- First run downloads the ONNX model weights from Hugging Face to `~/.cache/huggingface/hub/` (~15 min on slow links; subsequent runs load in ~4 seconds).

```powershell
$env:PYTHONUTF8 = "1"
& "<ASR_VENV_PYTHON>" "<SKILL_DIR>\scripts\transcribe.py" `
  --wav "<scratch>\audio_16k.wav" `
  --out "<scratch>\raw_segments.jsonl"
```

*Note:* If the speech is heavily bilingual Russian/English or contains extensive foreign code-switching, `gigaam-v4-e2e-rnnt` still performs very well, or you can re-check specific segments with another model if needed.

### 4. Inspect Diagnostics & Quality-Check

Run the diagnostic script:
```powershell
$env:PYTHONUTF8 = "1"
python "<SKILL_DIR>\scripts\inspect_transcript.py" `
  --jsonl "<scratch>\raw_segments.jsonl" `
  --lines-out "<scratch>\raw_lines.txt"
```

Look specifically at:
- **Empty segments** (often non-Russian phrases such as Aramaic/Latin/Greek quotes).
- **Silence gaps > 4.5s** (usually chapter breaks in audiobooks or pauses).
- **Latin-containing segments** (often English book titles, foreign terms, or short backchannels like `Okay.`, `Yeah.`, `Mm-hmm.`).
- **Heading candidates** (spoken chapters like `Глава первая...`).
- **Proper names & domain terminology** (author names, biblical/academic/technical terms — scan `raw_lines.txt`).

**Verifying unclear fragments (model-agnostic):**
- If your model **supports audio input**, extract tiny clips for questionable segments and listen directly:
  ```powershell
  ffmpeg -y -i "<scratch>\audio_16k.wav" -ss <START_SEC> -to <END_SEC> -c copy "<scratch>\clip.wav" -loglevel error
  ```
- If your model is **text-only**, verify questionable terms using context, source metadata/description, web search for exact names/book titles, and optionally re-running `gigaam-v4-e2e-rnnt` directly on the sliced NumPy chunk without VAD.

### 5. Prepare Optional `chapters.json` & `corrections.json`

`chapters.json` — ordered list of `[start_seconds, "Chapter title"]` (from the video description timestamps or spoken audiobook headings):
```json
[
  [0, "Вступление"],
  [120, "Глава 1. Название"]
]
```

`corrections.json` — surgical fixes verified from audio/context (never invent words):
```json
{
  "segment_overrides": {
    "0": "Исправленная строка целиком."
  },
  "drop_exact": ["Okay.", "Yeah.", "Mm-hmm."],
  "replacements": [
    ["Опечатка", "Исправление"]
  ]
}
```
*Tip:* Place longer/more specific phrases **before** shorter substrings in `replacements` so earlier rules don't partially rewrite later ones.

### 6. Build All Outputs (`MD`, `TXT`, `SRT`, `DOCX`)

Run `build_outputs.py` using a Python interpreter that has `python-docx` installed (typically global `python`):
```powershell
$env:PYTHONUTF8 = "1"
python "<SKILL_DIR>\scripts\build_outputs.py" `
  --jsonl "<scratch>\raw_segments.jsonl" `
  --out-dir "<OUTPUT_DIR>" `
  --title "<TITLE>" `
  --source "<URL_OR_LOCAL_PATH>" `
  --duration "<H:MM:SS>" `
  --chapters-json "<scratch>\chapters.json" `
  --corrections-json "<scratch>\corrections.json"
```

To convert an already-existing `transcript.md` directly into `transcript.docx`:
```powershell
$env:PYTHONUTF8 = "1"
python "<SKILL_DIR>\scripts\build_outputs.py" `
  --from-md "<PATH_TO_TRANSCRIPT_MD>" `
  --out-dir "<OUTPUT_DIR>"
```

### 7. Final Verification & Reporting

Verify:
1. All 4 files exist and are non-empty: `transcript.md`, `transcript.txt`, `transcript.srt`, `transcript.docx`.
2. Zero remaining occurrences of fixed typos in `transcript.md`.
3. Report clickable `file://` links to all 4 files, total duration, runtime/RTF, segment/word counts, and a brief summary of manual corrections.
4. Offer to delete temporary downloaded media/WAV files from `<scratch>` while keeping the Hugging Face model cache.
