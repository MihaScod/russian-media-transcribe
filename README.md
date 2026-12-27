# russian-media-transcribe

[English](#english) | [Русский](#русский)

---

## English

Free, local, high-accuracy transcription pipeline for Russian audio and video (URLs from Rutube, YouTube, VK, etc., or local media files) using **GigaAM v4 E2E RNN-T** (`onnx-asr` + `gigaam-vad`), packaged as an AI agent skill (`SKILL.md` + helper scripts).

### Features

- **Fully local & free:** runs on CPU via `onnx-asr` (`gigaam-v4-e2e-rnnt` + `gigaam-vad`), ~20–25× faster than real time on a modern CPU (no GPU required).
- **URL or local file input:** fetches audio metadata and streams via `yt-dlp` or reads local `.mp4`, `.mkv`, `.mov`, `.mp3`, `.m4a`, `.wav`, `.ogg`, etc.
- **Diagnostics & QA:** inspects silence gaps, empty segments, foreign/Latin fragments, and spoken chapter-heading candidates.
- **4 clean outputs:**
  - `transcript.md` — structured Markdown with metadata, TOC, chapter headings, and timestamped paragraphs.
  - `transcript.txt` — clean plain text grouped by chapters and paragraphs.
  - `transcript.srt` — monotonic timecoded subtitles.
  - `transcript.docx` — styled Microsoft Word document (also supports `--from-md` conversion).

### Contents

- `SKILL.md` — agent skill instructions and step-by-step workflow.
- `scripts/transcribe.py` — local ASR transcription with `GigaAM v4 E2E RNN-T` + `gigaam-vad` to incremental `raw_segments.jsonl`.
- `scripts/inspect_transcript.py` — diagnostics and numbered line dump (`raw_lines.txt`).
- `scripts/build_outputs.py` — applies optional `chapters.json` / `corrections.json` and exports `.md`, `.txt`, `.srt`, and `.docx`.

### Prerequisites

- Python 3.10–3.13
- `ffmpeg` and `ffprobe`
- `yt-dlp` (for URL inputs)
- `onnx-asr[cpu,hub]` in a dedicated virtual environment
- `python-docx` (for `.docx` export)

See [SKILL.md](SKILL.md) for full setup and usage instructions.

### Quick Setup (Windows PowerShell)

```powershell
py -3.13 -m venv "$env:USERPROFILE\.cache\russian-media-transcribe\asr_venv"
& "$env:USERPROFILE\.cache\russian-media-transcribe\asr_venv\Scripts\python.exe" -m pip install "onnx-asr[cpu,hub]"
pip install python-docx
```

### License

MIT — see [LICENSE](LICENSE).

---

## Русский

Бесплатный локальный пайплайн для качественной транскрибации русской речи из аудио и видео (по ссылкам с Rutube, YouTube, VK и др. или из локальных файлов) на базе **GigaAM v4 E2E RNN-T** (`onnx-asr` + `gigaam-vad`), оформленный как скилл для ИИ-агента (`SKILL.md` + вспомогательные скрипты).

### Возможности

- **Полностью локально и бесплатно:** работает на CPU через `onnx-asr` (`gigaam-v4-e2e-rnnt` + `gigaam-vad`), примерно в 20–25× быстрее реального времени на современном процессоре (GPU не требуется).
- **Ссылки и локальные файлы:** скачивает метаданные и аудио через `yt-dlp` либо работает напрямую с локальными `.mp4`, `.mkv`, `.mov`, `.mp3`, `.m4a`, `.wav`, `.ogg` и др.
- **Диагностика и проверка качества:** находит длинные паузы, пустые сегменты, иностранные/латинские фрагменты и кандидатов на заголовки глав.
- **4 готовых формата на выходе:**
  - `transcript.md` — структурированный Markdown с метаданными, оглавлением, главами и абзацами с таймкодами.
  - `transcript.txt` — чистый текст, сгруппированный по главам и абзацам.
  - `transcript.srt` — субтитры с монотонными таймкодами.
  - `transcript.docx` — оформленный документ Microsoft Word (поддерживается также прямая конвертация `--from-md`).

### Состав репозитория

- `SKILL.md` — инструкции скилла и пошаговый процесс работы.
- `scripts/transcribe.py` — локальное распознавание речи с `GigaAM v4 E2E RNN-T` + `gigaam-vad` с сохранением в `raw_segments.jsonl`.
- `scripts/inspect_transcript.py` — диагностика транскрипта и выгрузка пронумерованных строк (`raw_lines.txt`).
- `scripts/build_outputs.py` — применение опциональных `chapters.json` / `corrections.json` и экспорт в `.md`, `.txt`, `.srt` и `.docx`.

### Требования

- Python 3.10–3.13
- `ffmpeg` и `ffprobe`
- `yt-dlp` (для работы со ссылками)
- `onnx-asr[cpu,hub]` в отдельном виртуальном окружении
- `python-docx` (для экспорта в `.docx`)

Подробное описание настройки и запуска — в [SKILL.md](SKILL.md).

### Быстрая установка (Windows PowerShell)

```powershell
py -3.13 -m venv "$env:USERPROFILE\.cache\russian-media-transcribe\asr_venv"
& "$env:USERPROFILE\.cache\russian-media-transcribe\asr_venv\Scripts\python.exe" -m pip install "onnx-asr[cpu,hub]"
pip install python-docx
```

### Лицензия

MIT — см. [LICENSE](LICENSE).
