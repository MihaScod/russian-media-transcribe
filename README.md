# russian-media-transcribe

Free, local, high-accuracy transcription pipeline for Russian audio and video (URLs from Rutube, YouTube, VK, etc., or local media files) using **GigaAM v4 E2E RNN-T** (`onnx-asr` + `gigaam-vad`), packaged as an AI agent skill (`SKILL.md` + helper scripts).

## Features

- **Fully local & free:** runs on CPU via `onnx-asr` (`gigaam-v4-e2e-rnnt` + `gigaam-vad`), ~20–25× faster than real time on a modern CPU (no GPU required).
- **URL or local file input:** fetches audio metadata and streams via `yt-dlp` or reads local `.mp4`, `.mkv`, `.mov`, `.mp3`, `.m4a`, `.wav`, `.ogg`, etc.
- **Diagnostics & QA:** inspects silence gaps, empty segments, foreign/Latin fragments, and spoken chapter-heading candidates.
- **4 clean outputs:**
  - `transcript.md` — structured Markdown with metadata, TOC, chapter headings, and timestamped paragraphs.
  - `transcript.txt` — clean plain text grouped by chapters and paragraphs.
  - `transcript.srt` — monotonic timecoded subtitles.
  - `transcript.docx` — styled Microsoft Word document (also supports `--from-md` conversion).

## Contents

- `SKILL.md` — agent skill instructions and step-by-step workflow.
- `scripts/transcribe.py` — local ASR transcription with `GigaAM v4 E2E RNN-T` + `gigaam-vad` to incremental `raw_segments.jsonl`.
- `scripts/inspect_transcript.py` — diagnostics and numbered line dump (`raw_lines.txt`).
- `scripts/build_outputs.py` — applies optional `chapters.json` / `corrections.json` and exports `.md`, `.txt`, `.srt`, and `.docx`.

## Prerequisites

- Python 3.10–3.13
- `ffmpeg` and `ffprobe`
- `yt-dlp` (for URL inputs)
- `onnx-asr[cpu,hub]` in a dedicated virtual environment
- `python-docx` (for `.docx` export)

See [SKILL.md](SKILL.md) for full setup and usage instructions.

## Quick Setup (Windows PowerShell)

```powershell
py -3.13 -m venv "$env:USERPROFILE\.cache\russian-media-transcribe\asr_venv"
& "$env:USERPROFILE\.cache\russian-media-transcribe\asr_venv\Scripts\python.exe" -m pip install "onnx-asr[cpu,hub]"
pip install python-docx
```

## License

MIT — see [LICENSE](LICENSE).
