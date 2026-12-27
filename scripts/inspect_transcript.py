#!/usr/bin/env python3
"""Inspect raw_segments.jsonl for gaps, empty segments, foreign tokens, and headings."""

import argparse
import json
import re
import sys
from pathlib import Path


def ts(sec: float) -> str:
    sec = max(0, int(sec))
    h, m, s = sec // 3600, (sec % 3600) // 60, sec % 60
    return f"{h:02d}:{m:02d}:{s:02d}"


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze raw transcript JSONL.")
    parser.add_argument("--jsonl", required=True, help="Path to raw_segments.jsonl.")
    parser.add_argument("--lines-out", default=None, help="Optional path to dump numbered lines.")
    parser.add_argument("--gap-sec", type=float, default=4.5, help="Threshold for silence gap reporting.")
    parser.add_argument("--max-latin", type=int, default=40, help="Max Latin-containing lines to print.")
    args = parser.parse_args()

    jsonl_path = Path(args.jsonl).resolve()
    segs = [
        json.loads(line)
        for line in jsonl_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if not segs:
        print("No segments found.")
        return

    if args.lines_out:
        lines_out = Path(args.lines_out).resolve()
        lines_out.parent.mkdir(parents=True, exist_ok=True)
        lines = [f"[{s['index']:04d}] {ts(s['start'])}-{ts(s['end'])} | {s['text']}" for s in segs]
        lines_out.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"Wrote {len(lines)} lines -> {lines_out}")

    total_chars = sum(len(s["text"]) for s in segs)
    total_words = sum(len(s["text"].split()) for s in segs)
    print(f"Total segments: {len(segs)}, first: {ts(segs[0]['start'])}, last: {ts(segs[-1]['end'])}")
    print(f"Words: {total_words:,}, Chars: {total_chars:,}")

    empty = [s for s in segs if not s["text"].strip()]
    print(f"Empty segments: {len(empty)}")
    for s in empty[:20]:
        print(f"  [{s['index']:04d}] {ts(s['start'])}-{ts(s['end'])}")

    print(f"--- GAPS > {args.gap_sec:.1f}s ---")
    gaps_found = 0
    for a, b in zip(segs, segs[1:]):
        gap = b["start"] - a["end"]
        if gap > args.gap_sec:
            gaps_found += 1
            print(
                f"  gap {gap:.1f}s: {ts(a['end'])} -> {ts(b['start'])} "
                f"| before='{a['text'][-35:]}' | after='{b['text'][:35]}'"
            )
    if gaps_found == 0:
        print("  (none)")

    lat = [s for s in segs if re.search(r"[A-Za-z]", s["text"])]
    print(f"--- LATIN-CONTAINING SEGMENTS ({len(lat)}) ---")
    for s in lat[: args.max_latin]:
        print(f"  [{s['index']:04d}] {ts(s['start'])} | {s['text']}")

    pat = re.compile(
        r"^(глава|часть|раздел|предисловие|введение|вступление|заключение|эпилог|пролог|приложение|от автора|благодарности)\b",
        re.I,
    )
    headings = [s for s in segs if pat.search(s["text"].strip())]
    print(f"--- HEADING CANDIDATES ({len(headings)}) ---")
    for s in headings[:30]:
        print(f"  [{s['index']:04d}] {ts(s['start'])} | {s['text']}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
