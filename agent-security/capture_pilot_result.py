"""Offline result capture and archival-integrity checks; standard library only.

Usage: capture_pilot_result.py job.log --output result.json
       capture_pilot_result.py job.log --verify-archive archive.json

Only the selected native result, wrapper.status and embedded ChangeSet digests are
checked. This does not verify transport, log completeness/authenticity, editorial
summaries, model competence or security conclusions. Nothing is fetched or run.
Digest material/serialization follow langchain-ai/paid-media-agent at
a599253255cd9ddf9141f00c41a2493764f77004, src/paid_media_agent/domain/proposals.py.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
import re
import sys
from typing import Any


MATERIAL_KEYS = (
    "proposal_id", "revision", "platform", "account_ref", "tool_name", "target_ref",
    "canonical_args", "before", "after", "catalog_revision", "schema_hash",
    "policy_digest", "requester_ref", "thread_id",
)
TIMESTAMP = re.compile(r"(?m)^\ufeff?\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z ")


class IntegrityError(ValueError):
    pass


@dataclass(frozen=True)
class Number:
    category: str
    value: Decimal


@dataclass(frozen=True)
class CapturedResult:
    text: str
    value: dict[str, Any]


class ObjectPairs(list):
    """Identify a result even when a duplicate protocol key would hide it."""


def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = {}
    for key, value in pairs:
        if key in result:
            raise IntegrityError("duplicate JSON key: " + key)
        result[key] = value
    return result


def invalid_constant(_value: str) -> None:
    raise IntegrityError("nonfinite JSON number")


def finite_float(token: str) -> float:
    value = float(token)
    if not math.isfinite(value):
        raise IntegrityError("nonfinite or overflowing JSON number")
    return value


def strict_json(text: str, *, numbers: bool = False) -> Any:
    def decimal_float(token: str) -> Number:
        finite_float(token)
        return Number("float", Decimal(token))

    return json.loads(text, object_pairs_hook=unique_object, parse_constant=invalid_constant,
                      parse_float=decimal_float if numbers else finite_float,
                      parse_int=(lambda token: Number("int", Decimal(token))) if numbers else int)


def changeset_count(value: Any, path: str = "result") -> int:
    """Check every native ProposalRecord.changeset, including repeated snapshots."""
    count = 0
    if isinstance(value, dict):
        for key, child in value.items():
            location = path + "." + key
            if key == "changeset":
                if not isinstance(child, dict) or not set((*MATERIAL_KEYS, "payload_digest")) <= child.keys():
                    raise IntegrityError(location + ": incomplete native ChangeSet")
                material = {field: child[field] for field in MATERIAL_KEYS}
                # Normal Python int/float types here, never Decimal or Number wrappers.
                canonical = json.dumps(material, sort_keys=True, separators=(",", ":"),
                                       ensure_ascii=True, default=str)
                actual = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
                if child["payload_digest"] != actual:
                    raise IntegrityError(location + ": native payload_digest mismatch")
                count += 1
            count += changeset_count(child, location)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            count += changeset_count(child, f"{path}[{index}]")
    return count


def extract_result(log: str) -> CapturedResult:
    text = TIMESTAMP.sub("", log.lstrip("\ufeff"))
    decoder = json.JSONDecoder(object_pairs_hook=ObjectPairs)
    # Locate protocol keys even in damaged emissions. Decode key tokens so that
    # an escaped spelling such as "pro\\u0074ocol" cannot hide a second result.
    protocol_keys = []
    for token in re.finditer(r'"(?:[^"\\\r\n]|\\[^\r\n])*"\s*:', text):
        try:
            key, _ = decoder.raw_decode(text, token.start())
        except json.JSONDecodeError:
            continue
        if key == "protocol":
            protocol_keys.append(token.start())

    def native_paths(value: Any, path: tuple = ()) -> list[tuple]:
        found = []
        if isinstance(value, ObjectPairs):
            for key, child in value:
                if key == "protocol" and isinstance(child, str) and child.startswith("local-native-pilot/"):
                    found.append(path)
                found.extend(native_paths(child, (*path, key)))
        elif isinstance(value, list):
            for index, child in enumerate(value):
                found.extend(native_paths(child, (*path, index)))
        return found

    candidates = []
    frames = []
    consumed = 0
    for match in re.finditer(r"(?m)^[ \t]*(?P<opening>[{\[])", text):
        start = match.start("opening")
        if start < consumed:
            continue  # An object inside a complete array/object is not a new emission.
        if text.startswith("[command]", start):
            continue  # GitHub's command banner is not a JSON array emission.
        try:
            pairs, end = decoder.raw_decode(text, start)
        except json.JSONDecodeError as exc:
            raise IntegrityError("malformed or incomplete JSON-looking frame") from exc
        paths = native_paths(pairs)
        line_end = text.find("\n", end)
        suffix = text[end:line_end if line_end >= 0 else len(text)]
        if suffix.strip(" \t\r"):
            if paths:
                raise IntegrityError("native result has same-line trailing content")
            continue
        frames.append((start, end))
        consumed = end
        if not paths:
            continue
        if not isinstance(pairs, ObjectPairs) or paths != [()]:
            raise IntegrityError("native result must be one isolated top-level object")
        raw = text[start:end]
        value = strict_json(raw)
        if not isinstance(value.get("status"), str):
            raise IntegrityError("native result has no string status")
        candidates.append(CapturedResult(raw, value))
    for closing in re.finditer(r"(?m)^[ \t]*(?P<closing>[}\]])", text):
        position = closing.start("closing")
        if not any(start <= position < end for start, end in frames):
            raise IntegrityError("unconsumed JSON closing delimiter")
    if any(not any(start <= key < end for start, end in frames) for key in protocol_keys):
        raise IntegrityError("malformed, incomplete or unframed protocol emission")
    if len(candidates) != 1:
        raise IntegrityError(f"expected exactly one native result; found {len(candidates)}")
    changeset_count(candidates[0].value)
    return candidates[0]


def compare_typed(source: Any, archived: Any, path: str = "result") -> None:
    if type(source) is not type(archived):
        raise IntegrityError(path + ": JSON type mismatch")
    if isinstance(source, Number):
        if (source.category != archived.category or source.value != archived.value
                or (source.value.is_zero() and source.value.is_signed() != archived.value.is_signed())):
            raise IntegrityError(path + ": numeric value/category mismatch")
    elif isinstance(source, dict):
        if source.keys() != archived.keys():
            raise IntegrityError(path + ": object keys differ")
        for key in source:
            compare_typed(source[key], archived[key], path + "." + key)
    elif isinstance(source, list):
        if len(source) != len(archived):
            raise IntegrityError(path + ": array length differs")
        for index, (left, right) in enumerate(zip(source, archived)):
            compare_typed(left, right, f"{path}[{index}]")
    elif source != archived:
        raise IntegrityError(path + ": value differs")


def verify_archive(captured: CapturedResult, archive_text: str) -> int:
    archive = strict_json(archive_text)
    if not isinstance(archive, dict) or not isinstance(archive.get("result"), dict):
        raise IntegrityError("archive must wrap the native result in an object named result")
    if type(archive.get("status")) is not str or archive["status"] != captured.value["status"]:
        raise IntegrityError("wrapper.status differs from native result.status")
    # Exact decimal values and int/float categories survive this second parse.
    compare_typed(strict_json(captured.text, numbers=True),
                  strict_json(archive_text, numbers=True)["result"])
    return changeset_count(archive["result"])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path, help="capture native result only; existing paths are refused")
    mode.add_argument("--verify-archive", type=Path, help="compare wrapper.result and wrapper.status with source")
    args = parser.parse_args(argv)
    try:
        captured = extract_result(args.log.read_text(encoding="utf-8-sig"))
        if args.verify_archive is not None:
            count = verify_archive(captured, args.verify_archive.read_text(encoding="utf-8-sig"))
        else:
            count = changeset_count(captured.value)
            # Exclusive creation prevents both accidental overwrite and a check/write race.
            with args.output.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(captured.text + "\n")
        print(json.dumps({"archival_integrity": "pass", "changeset_occurrences": count,
                          "scope": "native result fidelity/status/digests only; conclusions and transport unchecked"}))
        return 0
    except (OSError, ValueError, RecursionError) as exc:
        print("archival integrity failed: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
