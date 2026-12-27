#!/usr/bin/env python3
"""Build transcript.md, transcript.txt, transcript.srt, and transcript.docx from raw_segments.jsonl."""

import argparse
import json
import re
import sys
from pathlib import Path


def fmt_hhmmss(sec: float) -> str:
    s = max(0, int(sec))
    h, m, r = s // 3600, (s % 3600) // 60, s % 60
    return f"{h:02d}:{m:02d}:{r:02d}"


def fmt_srt(sec: float) -> str:
    ms = max(0, int(round(sec * 1000)))
    h = ms // 3600000
    ms %= 3600000
    m = ms // 60000
    ms %= 60000
    s = ms // 1000
    ms %= 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def merge_into_paragraphs(items: list[dict], max_chars: int = 750, gap_break: float = 2.0) -> list[dict]:
    paras = []
    cur_text = []
    cur_start = None
    cur_end = None
    cur_len = 0

    for item in items:
        txt = item["text"]
        if not txt:
            continue
        need_break = False
        if cur_text:
            gap = item["start"] - cur_end
            prev_ends_sentence = cur_text[-1][-1] in ".!?…"
            if gap >= gap_break and prev_ends_sentence:
                need_break = True
            elif cur_len + len(txt) > max_chars and prev_ends_sentence:
                need_break = True
        if need_break:
            paras.append({"start": cur_start, "end": cur_end, "text": " ".join(cur_text)})
            cur_text, cur_start, cur_end, cur_len = [], None, None, 0

        if cur_start is None:
            cur_start = item["start"]
        cur_end = item["end"]
        cur_text.append(txt)
        cur_len += len(txt) + 1

    if cur_text:
        paras.append({"start": cur_start, "end": cur_end, "text": " ".join(cur_text)})
    return paras


def apply_corrections(idx: int, text: str, corrections: dict) -> str:
    overrides = corrections.get("segment_overrides", {})
    if str(idx) in overrides:
        return str(overrides[str(idx)]).strip()
    drop_exact = set(corrections.get("drop_exact", []))
    t = text.strip()
    if t in drop_exact:
        return ""
    for pair in corrections.get("replacements", []):
        if isinstance(pair, (list, tuple)) and len(pair) == 2:
            old, new = pair
            if old in t:
                t = t.replace(old, new)
    return re.sub(r"\s{2,}", " ", t).strip()


def write_docx(
    out_path: Path,
    title: str,
    meta: list[tuple[str, str]],
    chapters: list[tuple[float, str]],
    chapter_paras: list[list[dict]],
) -> None:
    try:
        from docx import Document
        from docx.shared import Pt, RGBColor, Cm
        from docx.enum.text import WD_ALIGN_PARAGRAPH
    except ImportError as exc:
        raise RuntimeError(
            "python-docx is required for DOCX export. Install with: pip install python-docx"
        ) from exc

    doc = Document()

    # Margins & default typography
    for section in doc.sections:
        section.top_margin = Cm(2.0)
        section.bottom_margin = Cm(2.0)
        section.left_margin = Cm(2.2)
        section.right_margin = Cm(2.0)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.15

    # Title
    h = doc.add_heading(title, level=0)
    h.alignment = WD_ALIGN_PARAGRAPH.LEFT
    for run in h.runs:
        run.font.name = "Calibri"
        run.font.color.rgb = RGBColor(0x1F, 0x29, 0x37)

    # Metadata block
    if meta:
        for label, value in meta:
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(2)
            r1 = p.add_run(f"{label}: ")
            r1.bold = True
            r1.font.size = Pt(10)
            r1.font.color.rgb = RGBColor(0x37, 0x41, 0x51)
            r2 = p.add_run(value)
            r2.font.size = Pt(10)
            r2.font.color.rgb = RGBColor(0x4B, 0x55, 0x63)

    # Table of contents (chapters list)
    non_empty = [(ch, paras) for ch, paras in zip(chapters, chapter_paras) if paras]
    if len(non_empty) > 1:
        toc_h = doc.add_heading("Содержание", level=1)
        for run in toc_h.runs:
            run.font.name = "Calibri"
            run.font.color.rgb = RGBColor(0x1F, 0x29, 0x37)
        for (ch_start, ch_title), _ in non_empty:
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.left_indent = Cm(0.5)
            rt = p.add_run(f"{fmt_hhmmss(ch_start)}  ")
            rt.font.name = "Consolas"
            rt.font.size = Pt(9.5)
            rt.font.color.rgb = RGBColor(0x6B, 0x72, 0x80)
            rn = p.add_run(ch_title)
            rn.font.size = Pt(10.5)

    # Body by chapter
    for (ch_start, ch_title), paras in non_empty:
        ch_heading = doc.add_heading(f"{fmt_hhmmss(ch_start)} — {ch_title}", level=1)
        ch_heading.paragraph_format.space_before = Pt(14)
        ch_heading.paragraph_format.space_after = Pt(6)
        for run in ch_heading.runs:
            run.font.name = "Calibri"
            run.font.color.rgb = RGBColor(0x1E, 0x3A, 0x5F)

        for para in paras:
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.line_spacing = 1.15
            rt = p.add_run(f"[{fmt_hhmmss(para['start'])}] ")
            rt.bold = True
            rt.font.size = Pt(9.5)
            rt.font.color.rgb = RGBColor(0x6B, 0x72, 0x80)
            rb = p.add_run(para["text"])
            rb.font.size = Pt(11)
            rb.font.color.rgb = RGBColor(0x11, 0x18, 0x27)

    doc.save(str(out_path))


def convert_md_to_docx(md_path: Path, docx_path: Path) -> None:
    """Fallback direct converter from an already-edited transcript.md into transcript.docx."""
    lines = md_path.read_text(encoding="utf-8").splitlines()
    title = md_path.stem
    meta: list[tuple[str, str]] = []
    chapters: list[tuple[float, str]] = []
    chapter_paras: list[list[dict]] = []

    in_toc = False
    cur_paras: list[dict] = []

    def parse_hms(hms: str) -> float:
        parts = [int(x) for x in hms.strip().split(":")]
        if len(parts) == 3:
            return parts[0] * 3600 + parts[1] * 60 + parts[2]
        if len(parts) == 2:
            return parts[0] * 60 + parts[1]
        return 0.0

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("# "):
            title = line[2:].strip()
            in_toc = False
        elif line.startswith("## Содержание"):
            in_toc = True
        elif line.startswith("## "):
            in_toc = False
            heading = line[3:].strip()
            m = re.match(r"^(\d{2}:\d{2}:\d{2})\s+[—-]\s+(.*)$", heading)
            if m:
                ch_start, ch_title = parse_hms(m.group(1)), m.group(2).strip()
            else:
                ch_start, ch_title = 0.0, heading
            chapters.append((ch_start, ch_title))
            cur_paras = []
            chapter_paras.append(cur_paras)
        elif in_toc:
            continue
        elif line.startswith("- **") and ":**" in line:
            m = re.match(r"^-\s+\*\*(.+?):\*\*\s*(.+)$", line)
            if m:
                meta.append((m.group(1).strip(), m.group(2).replace("`", "").strip()))
        else:
            m = re.match(r"^\*\*\[(\d{2}:\d{2}:\d{2})\]\*\*\s*(.+)$", line)
            if not chapters:
                chapters.append((0.0, "Транскрипт"))
                cur_paras = []
                chapter_paras.append(cur_paras)
            if m:
                cur_paras.append({"start": parse_hms(m.group(1)), "text": m.group(2).strip()})
            else:
                cur_paras.append({"start": 0.0, "text": line})

    write_docx(docx_path, title, meta, chapters, chapter_paras)
    print(f"Converted {md_path} -> {docx_path} ({docx_path.stat().st_size:,} bytes)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Export MD/TXT/SRT/DOCX from transcript JSONL or MD.")
    parser.add_argument("--jsonl", default=None, help="Path to raw_segments.jsonl.")
    parser.add_argument("--from-md", default=None, help="Convert an existing transcript.md directly to DOCX.")
    parser.add_argument("--out-dir", required=True, help="Output directory.")
    parser.add_argument("--title", default="Транскрипт", help="Document title.")
    parser.add_argument("--source", default="", help="Source URL or file path.")
    parser.add_argument("--duration", default="", help="Duration string (e.g. 1:27:45).")
    parser.add_argument("--meta-json", default=None, help="Optional JSON file with list of [label, value] pairs.")
    parser.add_argument("--chapters-json", default=None, help="Optional JSON file with list of [start_sec, title].")
    parser.add_argument("--corrections-json", default=None, help="Optional JSON file with overrides/replacements.")
    parser.add_argument("--max-para-chars", type=int, default=750)
    parser.add_argument("--no-docx", action="store_true", help="Skip DOCX generation.")
    args = parser.parse_args()

    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.from_md:
        md_path = Path(args.from_md).resolve()
        convert_md_to_docx(md_path, out_dir / "transcript.docx")
        return

    if not args.jsonl:
        raise ValueError("Provide either --jsonl or --from-md.")

    raw = [
        json.loads(line)
        for line in Path(args.jsonl).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    corrections = {}
    if args.corrections_json:
        corrections = json.loads(Path(args.corrections_json).read_text(encoding="utf-8"))

    cleaned = []
    for r in raw:
        t = apply_corrections(r["index"], r["text"], corrections)
        if t:
            cleaned.append({"start": float(r["start"]), "end": float(r["end"]), "text": t})

    if args.chapters_json:
        raw_ch = json.loads(Path(args.chapters_json).read_text(encoding="utf-8"))
        chapters = [(float(s), str(name)) for s, name in raw_ch]
    else:
        chapters = [(0.0, "Транскрипт")]

    # Bucket segments by chapter
    chapter_buckets = [[] for _ in chapters]
    for seg in cleaned:
        ch_idx = 0
        for i, (ch_start, _) in enumerate(chapters):
            if seg["start"] >= ch_start:
                ch_idx = i
        chapter_buckets[ch_idx].append(seg)

    chapter_paras = [merge_into_paragraphs(b, max_chars=args.max_para_chars) for b in chapter_buckets]

    # Metadata
    meta: list[tuple[str, str]] = []
    if args.source:
        meta.append(("Источник", args.source))
    if args.duration:
        meta.append(("Длительность", args.duration))
    if args.meta_json:
        for k, v in json.loads(Path(args.meta_json).read_text(encoding="utf-8")):
            meta.append((str(k), str(v)))
    meta.append(
        ("Транскрибация", "локальная модель GigaAM v4 E2E RNN-T (onnx-asr + gigaam-vad)")
    )

    # 1. SRT
    srt_blocks = []
    prev_end = -1.0
    for i, seg in enumerate(cleaned, start=1):
        start = max(seg["start"], prev_end)
        end = max(seg["end"], start + 0.3)
        prev_end = end
        srt_blocks.append(f"{i}\n{fmt_srt(start)} --> {fmt_srt(end)}\n{seg['text']}\n")
    srt_path = out_dir / "transcript.srt"
    srt_path.write_text("\n".join(srt_blocks), encoding="utf-8")

    # 2. Markdown & TXT
    md_lines = [f"# {args.title}", ""]
    for label, value in meta:
        md_lines.append(f"- **{label}:** {value}")
    md_lines.append("")
    if len([p for p in chapter_paras if p]) > 1:
        md_lines.append("## Содержание")
        md_lines.append("")
        for (ch_start, ch_title), paras in zip(chapters, chapter_paras):
            if paras:
                md_lines.append(f"- `{fmt_hhmmss(ch_start)}` — {ch_title}")
        md_lines.append("")

    txt_lines = [args.title]
    for label, value in meta:
        txt_lines.append(f"{label}: {value}")
    txt_lines.extend(["=" * 78, ""])

    for (ch_start, ch_title), paras in zip(chapters, chapter_paras):
        if not paras:
            continue
        md_lines.append(f"## {fmt_hhmmss(ch_start)} — {ch_title}")
        md_lines.append("")
        txt_lines.append(f"\n[{fmt_hhmmss(ch_start)}] {ch_title}\n" + "-" * 60)
        for p in paras:
            md_lines.append(f"**[{fmt_hhmmss(p['start'])}]** {p['text']}")
            md_lines.append("")
            txt_lines.append(p["text"])
            txt_lines.append("")

    md_path = out_dir / "transcript.md"
    txt_path = out_dir / "transcript.txt"
    md_path.write_text("\n".join(md_lines), encoding="utf-8")
    txt_path.write_text("\n".join(txt_lines), encoding="utf-8")

    # 3. DOCX
    docx_path = out_dir / "transcript.docx"
    if not args.no_docx:
        write_docx(docx_path, args.title, meta, chapters, chapter_paras)

    total_chars = sum(len(s["text"]) for s in cleaned)
    total_words = sum(len(s["text"].split()) for s in cleaned)
    print(f"Cleaned segments: {len(cleaned)} (from {len(raw)} raw)")
    print(f"Words: {total_words:,}, Chars: {total_chars:,}")
    outputs = [md_path, txt_path, srt_path] + ([] if args.no_docx else [docx_path])
    for p in outputs:
        print(f"  {p.name}: {p.stat().st_size:,} bytes")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
