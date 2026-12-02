#!/usr/bin/env python3
"""claim-clipper — a clip with no source span never enters the list."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

STOP = {
    "a", "an", "the", "and", "or", "but", "if", "then", "for", "to", "of", "in",
    "on", "at", "by", "with", "from", "as", "is", "are", "was", "were", "be",
    "it", "this", "that", "i", "you", "we", "they", "my", "your", "our", "do",
    "does", "did", "can", "could", "should", "would", "will", "just", "so",
    "about", "into", "not", "no", "what", "when", "where", "who", "why", "how",
    "have", "has", "had", "their", "them", "me", "us", "than", "then",
}


def fold(text: str) -> str:
    return re.sub(r"\s+", " ", text.casefold().replace("’", "'")).strip()


def bare(text: str) -> str:
    return fold(text).strip(" .!?")


def numerals(text: str) -> list[str]:
    return re.findall(r"\d+(?:\.\d+)?", text)


def content(text: str) -> set[str]:
    return {word for word in re.findall(r"[a-z0-9']+", fold(text)) if word not in STOP and len(word) > 2}


def one_sentence(text: str) -> bool:
    parts = [part for part in re.split(r"[.!?]+", text.strip()) if part.strip()]
    return len(parts) == 1


def parse_clock(value: object) -> float:
    if isinstance(value, bool) or value is None:
        raise ValueError("timestamp must be a clock time")
    if isinstance(value, (int, float)):
        if value < 0:
            raise ValueError("timestamp must be a clock time")
        return float(value)
    if not isinstance(value, str) or not value.strip():
        raise ValueError("timestamp must be a clock time")
    text = value.strip()
    if re.fullmatch(r"\d+(?:\.\d+)?", text):
        return float(text)
    parts = text.split(":")
    if not 2 <= len(parts) <= 3:
        raise ValueError("timestamp must be a clock time")
    try:
        nums = [float(part) for part in parts]
    except ValueError as exc:
        raise ValueError("timestamp must be a clock time") from exc
    if any(num < 0 for num in nums):
        raise ValueError("timestamp must be a clock time")
    if len(nums) == 2:
        return nums[0] * 60 + nums[1]
    return nums[0] * 3600 + nums[1] * 60 + nums[2]


def covers(clip_start: float, clip_end: float, seg_start: float, seg_end: float) -> bool:
    if seg_end == seg_start:
        return clip_start <= seg_start <= clip_end
    return clip_start < seg_end and seg_start < clip_end


def check(packet: dict) -> dict:
    transcript = packet.get("transcript")
    clips = packet.get("clips")
    if not isinstance(transcript, list) or not transcript:
        raise ValueError("transcript required")
    if not isinstance(clips, list) or not clips:
        raise ValueError("clips required")
    segments = []
    for segment in transcript:
        if not isinstance(segment, dict):
            raise ValueError("each transcript segment must be an object")
        text = str(segment.get("text", "")).strip()
        if not text or "start" not in segment:
            raise ValueError("each transcript segment needs start and text")
        segments.append(segment)
    kept: list[dict] = []
    rejected: list[dict] = []
    for index, clip in enumerate(clips, start=1):
        reasons: list[str] = []
        if not isinstance(clip, dict):
            rejected.append({"index": index, "reasons": ["clip must be an object"]})
            continue
        claim = str(clip.get("claim", "")).strip()
        source = str(clip.get("source", "")).strip()
        first = str(clip.get("first_sentence", "")).strip()
        caption = str(clip.get("caption", "")).strip()
        if not source or len(fold(source)) < 8:
            reasons.append("a sentence with no source span never enters the clip")
        host = next((segment for segment in segments if source and fold(source) in fold(str(segment.get("text", "")))), None)
        if source and host is None:
            reasons.append("source span is not in the transcript")
        if not one_sentence(claim):
            reasons.append("claim must be one sentence")
        elif source and fold(claim) not in fold(source):
            claim_words = content(claim)
            source_words = content(source)
            if not claim_words or len(claim_words & source_words) / len(claim_words) < 0.5:
                reasons.append("claim is not supported by the source span")
        for number in numerals(claim):
            if number not in source:
                reasons.append("claim adds a number that is not in the source")
                break
        if not first:
            reasons.append("new first sentence required")
        elif claim and bare(first) == bare(claim):
            reasons.append("first sentence must be new")
        for number in numerals(first):
            if number not in source:
                reasons.append("first sentence adds a number that is not in the source")
                break
        if not caption:
            reasons.append("caption required")
        for number in numerals(caption):
            if number not in source:
                reasons.append("caption adds a number that is not in the source")
                break
        if host is not None and "start" in clip and "end" in clip:
            try:
                clip_start = parse_clock(clip["start"])
                clip_end = parse_clock(clip["end"])
                seg_start = parse_clock(host["start"])
                seg_end = parse_clock(host["end"]) if host.get("end") not in (None, "") else seg_start
            except ValueError:
                reasons.append("timestamp must be a clock time")
            else:
                if clip_end <= clip_start:
                    reasons.append("end must be after start")
                elif not covers(clip_start, clip_end, seg_start, seg_end):
                    reasons.append("timestamp does not cover the source line")
        else:
            if host is not None:
                reasons.append("timestamp required")
        if reasons:
            rejected.append({"index": index, "claim": claim, "reasons": reasons})
            continue
        kept.append({
            "start": clip["start"],
            "end": clip["end"],
            "claim": claim,
            "source": source,
            "first_sentence": first,
            "caption": caption,
            "supported": True,
        })
    return {
        "pass": bool(kept),
        "clips": kept,
        "rejected": rejected,
        "violations": [] if kept else ["no supported clip remains"],
    }


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) != 2 or argv[0] != "check":
        payload = {"pass": False, "violations": ["usage: clipper.py check <clips.json>"]}
        json.dump(payload, sys.stdout, indent=2)
        sys.stdout.write("\n")
        return 2
    path = Path(argv[1])
    try:
        packet = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        payload = {"pass": False, "violations": [f"could not read {path.name}: {exc}"]}
        json.dump(payload, sys.stdout, indent=2)
        sys.stdout.write("\n")
        return 2
    if not isinstance(packet, dict):
        payload = {"pass": False, "violations": ["expected a JSON object"]}
        json.dump(payload, sys.stdout, indent=2)
        sys.stdout.write("\n")
        return 2
    try:
        result = check(packet)
    except ValueError as exc:
        result = {"pass": False, "violations": [str(exc)]}
        json.dump(result, sys.stdout, indent=2)
        sys.stdout.write("\n")
        return 1
    json.dump(result, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
