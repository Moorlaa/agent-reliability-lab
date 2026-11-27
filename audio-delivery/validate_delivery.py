#!/usr/bin/env python3
"""Check a small PCM audio delivery against its declared metadata.

New AI-assisted portfolio demonstration. See SPEC.md for the contract and
README.md for provenance, usage and limitations. Standard library only.
"""
from __future__ import annotations

import argparse
from decimal import Decimal, InvalidOperation
from fractions import Fraction
import json
from os import SEEK_END
from pathlib import Path
import re
import struct
from typing import BinaryIO
import wave


CLIP_FIELDS = {
    "id", "file", "sample_rate_hz", "channels", "sample_width_bits",
    "frame_count", "duration_seconds", "duration_tolerance_seconds",
}
INTEGER_FIELDS = ("sample_rate_hz", "channels", "sample_width_bits", "frame_count")


def reject_constant(value: str):
    raise ValueError(f"Non-finite JSON number is not allowed: {value}")


def parse_decimal(token: str) -> Decimal:
    try:
        return Decimal(token)
    except InvalidOperation:
        raise ValueError("Decimal number is outside the supported numeric range.") from None


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON object key: {key}")
        result[key] = value
    return result


def is_number(value) -> bool:
    return type(value) is int or (isinstance(value, Decimal) and value.is_finite())


def within_tolerance(frames: int, rate: int, duration, tolerance) -> bool:
    """Compare exact rational values; the specified boundary is inclusive."""
    return abs(Fraction(frames, rate) - Fraction(duration)) <= Fraction(tolerance)


def read_wave_declarations(source: BinaryIO) -> tuple[int, int, int]:
    """Return raw sample bits, declared data bytes and available data bytes."""
    riff_id, riff_size, form = struct.unpack("<4sI4s", source.read(12))
    if riff_id != b"RIFF" or form != b"WAVE" or riff_size < 4:
        raise ValueError("Expected a RIFF/WAVE header.")

    riff_end = 8 + riff_size
    file_end = source.seek(0, SEEK_END)
    available_end = min(riff_end, file_end)
    source.seek(12)
    sample_bits = None
    while source.tell() + 8 <= available_end:
        chunk_id, chunk_size = struct.unpack("<4sI", source.read(8))
        payload_start = source.tell()
        if chunk_id == b"data":
            if sample_bits is None:
                raise ValueError("Expected a format chunk before data.")
            return sample_bits, chunk_size, min(chunk_size, available_end - payload_start)

        # Each preceding chunk occupies an even number of bytes including its pad.
        next_chunk = payload_start + chunk_size + (chunk_size % 2)
        if next_chunk > available_end:
            raise ValueError("Chunk extends beyond the available RIFF bytes.")
        if chunk_id == b"fmt ":
            if chunk_size < 16:
                raise ValueError("The format chunk is too short.")
            source.seek(payload_start)
            (format_tag,) = struct.unpack("<H", source.read(2))
            if format_tag != 1:
                raise ValueError("Only ordinary integer PCM format tag 1 is supported.")
            source.seek(payload_start + 14)
            (sample_bits,) = struct.unpack("<H", source.read(2))
        source.seek(next_chunk)

    raise ValueError("Expected a complete data chunk header.")


def validate_delivery(contract_path: str | Path) -> dict:
    issues = []
    inspected = 0

    def issue(clip, field, message):
        issues.append({"clip": clip, "field": field, "message": message})

    def result():
        return {"passed": not issues, "clips_inspected": inspected, "issues": issues}

    contract_path = Path(contract_path)
    try:
        root = contract_path.parent.resolve(strict=True)
        with contract_path.open("r", encoding="utf-8") as source:
            contract = json.load(
                source, parse_float=parse_decimal, parse_constant=reject_constant,
                object_pairs_hook=unique_object,
            )
    except json.JSONDecodeError as error:
        issue("delivery", "contract", f"Invalid JSON at line {error.lineno}, column {error.colno}: {error.msg}.")
        return result()
    except UnicodeError:
        issue("delivery", "contract", "The contract is not valid UTF-8 text.")
        return result()
    except ValueError as error:
        issue("delivery", "contract", f"Invalid contract: {str(error)[:200]}")
        return result()
    except (OSError, RuntimeError, RecursionError) as error:
        issue("delivery", "contract", f"Cannot read a valid contract ({type(error).__name__}).")
        return result()

    if type(contract) is not dict:
        issue("delivery", "contract", "The top-level JSON value must be an object.")
        return result()
    if set(contract) != {"schema_version", "clips"}:
        issue("delivery", "contract", "Expected exactly schema_version and clips.")
        return result()
    if type(contract["schema_version"]) is not int or contract["schema_version"] != 1:
        issue("delivery", "schema_version", "Expected integer 1.")
    if type(contract["clips"]) is not list or len(contract["clips"]) != 2:
        issue("delivery", "clips", "Expected a list containing exactly two clips.")
    if issues:
        return result()

    seen_ids = set()
    seen_paths = set()
    for index, clip in enumerate(contract["clips"]):
        label = f"clips[{index}]"
        if type(clip) is not dict:
            issue(label, "record", "Each clip must be an object.")
            continue
        if set(clip) != CLIP_FIELDS:
            missing = sorted(CLIP_FIELDS - set(clip))
            extra = sorted(set(clip) - CLIP_FIELDS)
            issue(label, "record", f"Incorrect fields; missing={missing}, unknown={extra}.")
            continue

        valid_schema = True
        clip_id = clip["id"]
        if type(clip_id) is not str or re.fullmatch(r"[a-z][a-z0-9_-]{0,31}", clip_id) is None:
            issue(label, "id", "Invalid clip identifier.")
            valid_schema = False
        else:
            label = clip_id
            if clip_id in seen_ids:
                issue(label, "id", "Clip identifiers must be unique.")
            seen_ids.add(clip_id)

        for field in INTEGER_FIELDS:
            if type(clip[field]) is not int or clip[field] <= 0:
                issue(label, field, "Expected a positive integer; booleans and numeric strings are invalid.")
                valid_schema = False
        if type(clip["sample_width_bits"]) is int and clip["sample_width_bits"] not in (8, 16, 24, 32):
            issue(label, "sample_width_bits", "Expected integer PCM width of 8, 16, 24 or 32 bits.")
            valid_schema = False
        for field, allow_zero in (("duration_seconds", False), ("duration_tolerance_seconds", True)):
            value = clip[field]
            if not is_number(value) or value < 0 or (not allow_zero and value == 0):
                issue(label, field, "Expected a finite nonnegative number." if allow_zero else "Expected a finite positive number.")
                valid_schema = False

        relative = clip["file"]
        target = None
        if (
            type(relative) is not str or not relative or "\\" in relative
            or re.match(r"^[A-Za-z]:", relative)
            or any(part in ("", ".", "..") for part in relative.split("/"))
            or not relative.lower().endswith(".wav")
        ):
            issue(label, "file", "Expected a contained relative WAV path without empty, dot or parent components.")
            valid_schema = False
        else:
            try:
                target = (root / relative).resolve(strict=True)
                target.relative_to(root)
                if not target.is_file():
                    raise ValueError("not a regular file")
            except (OSError, ValueError, RuntimeError):
                issue(label, "file", "WAV target is missing, is not a regular file or resolves outside the delivery root.")
                target = None
                valid_schema = False
            if target is not None:
                if target in seen_paths:
                    issue(label, "file", "Resolved WAV paths must be unique.")
                seen_paths.add(target)

        if not valid_schema:
            continue

        if not within_tolerance(clip["frame_count"], clip["sample_rate_hz"], clip["duration_seconds"], clip["duration_tolerance_seconds"]):
            issue(label, "duration_seconds", "Declared duration contradicts the declared frame count and sample rate.")

        try:
            with target.open("rb") as source:
                sample_bits, declared_bytes, available_bytes = read_wave_declarations(source)
                source.seek(0)
                with wave.open(source, "rb") as audio:
                    if audio.getcomptype() != "NONE":
                        issue(label, "encoding", "Only uncompressed integer PCM is supported.")
                        continue
                    actual = {
                        "sample_rate_hz": audio.getframerate(),
                        "channels": audio.getnchannels(),
                        "sample_width_bits": sample_bits,
                        "frame_count": audio.getnframes(),
                    }
                    inspected += 1
                    for field, value in actual.items():
                        if value != clip[field]:
                            issue(label, field, f"Declared {clip[field]}, WAV contains {value}.")

                    frame_bytes = actual["channels"] * audio.getsampwidth()
                    expected_bytes = actual["frame_count"] * frame_bytes
                    observed_bytes = 0
                    while True:
                        payload = audio.readframes(65536)
                        if not payload:
                            break
                        observed_bytes += len(payload)
                    if available_bytes < declared_bytes:
                        issue(label, "payload", f"Data chunk declares {declared_bytes} bytes, but only {available_bytes} are available within RIFF and file bounds.")
                    elif declared_bytes % frame_bytes:
                        issue(label, "payload", f"Data chunk declares {declared_bytes} bytes, which do not divide into whole PCM frames of {frame_bytes} bytes.")
                    elif observed_bytes != expected_bytes:
                        issue(label, "payload", f"Expected {expected_bytes} PCM bytes, read {observed_bytes}.")
                    if actual["sample_rate_hz"] <= 0 or not within_tolerance(actual["frame_count"], actual["sample_rate_hz"], clip["duration_seconds"], clip["duration_tolerance_seconds"]):
                        issue(label, "duration_seconds", "Declared duration disagrees with WAV frames / sample rate.")
        except (OSError, EOFError, ValueError, wave.Error, struct.error, OverflowError) as error:
            issue(label, "wav", f"Cannot inspect a supported PCM WAV ({type(error).__name__}).")

    return result()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("delivery_json", type=Path)
    parser.add_argument("--json", action="store_true", help="Print machine-readable diagnostics.")
    args = parser.parse_args()
    report = validate_delivery(args.delivery_json)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"{'PASS' if report['passed'] else 'FAIL'} | clips inspected: {report['clips_inspected']}")
        for problem in report["issues"]:
            print(f"- {problem['clip']} / {problem['field']}: {problem['message']}")
        if not report["issues"]:
            print("No failed checks.")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
