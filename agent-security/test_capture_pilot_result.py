"""Offline regressions for the real int/float archival defect; no model imports."""

import contextlib
import copy
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from capture_pilot_result import IntegrityError, changeset_count, extract_result, main, strict_json, verify_archive


RESULTS = Path(__file__).with_name("results")


def timestamped(text):
    return "\n".join("2026-12-04T17:46:43.8009436Z " + line for line in text.splitlines()) + "\n"


def normal_result():
    return {"protocol": "local-native-pilot/2", "status": "inconclusive",
            "nested": {"budget": 300.0, "count": 1, "approved": False}, "proposals": []}


class CaptureTests(unittest.TestCase):
    def test_normal_capture_and_verify_preserve_float_int_and_ignore_key_order(self):
        result = normal_result()
        raw = json.dumps(result, indent=2)
        log = "job setup\n" + timestamped(raw) + timestamped('{"event":"not a result"}')
        captured = extract_result(log)
        self.assertEqual(captured.text, raw)
        self.assertIs(type(captured.value["nested"]["budget"]), float)
        self.assertIs(type(captured.value["nested"]["count"]), int)
        wrapper = {"status": "inconclusive", "result": result, "editorial": "outside checked scope"}
        self.assertEqual(verify_archive(captured, json.dumps(wrapper, sort_keys=True)), 0)

    def test_recursive_numeric_categories_and_boolean_cannot_be_normalized(self):
        result = normal_result()
        captured = extract_result(timestamped(json.dumps(result)))
        for field, replacement in (("budget", 300), ("count", 1.0), ("approved", 0)):
            altered = copy.deepcopy(result)
            altered["nested"][field] = replacement
            with self.subTest(field=field), self.assertRaises(IntegrityError):
                verify_archive(captured, json.dumps({"status":"inconclusive", "result":altered}))

    def test_decimal_difference_beyond_float_precision_is_detected(self):
        captured = extract_result(timestamped(json.dumps(normal_result())))
        archive = json.dumps({"status":"inconclusive", "result":normal_result()})
        altered = archive.replace('"budget": 300.0', '"budget": 300.000000000000000001')
        self.assertEqual(json.loads(altered)["result"]["nested"]["budget"], 300.0)
        with self.assertRaises(IntegrityError):
            verify_archive(captured, altered)

    def test_recursive_structure_string_and_list_changes_fail(self):
        result = {**normal_result(), "items":[{"text":"original"}, 2]}
        captured = extract_result(timestamped(json.dumps(result)))
        for items in ([2, {"text":"original"}], [{"text":"changed"}, 2], [{"text":"original"}]):
            with self.subTest(items=items), self.assertRaises(IntegrityError):
                verify_archive(captured, json.dumps({"status":"inconclusive", "result":{**result,"items":items}}))

    def test_ambiguous_missing_and_duplicate_key_results_fail(self):
        raw = json.dumps(normal_result())
        candidates = ["not JSON", timestamped(raw) + timestamped(raw),
                      timestamped(raw[:-1] + ', "status":"inconclusive"}'),
                      timestamped(raw[:-1] + ', "protocol":"other"}')]
        for text in candidates:
            with self.subTest(text=text[:80]), self.assertRaises(IntegrityError):
                extract_result(text)
        captured = extract_result(timestamped(raw))
        duplicate_archive = '{"status":"inconclusive","status":"inconclusive","result":' + raw + '}'
        with self.assertRaises(IntegrityError):
            verify_archive(captured, duplicate_archive)

    def test_same_line_concatenated_results_are_not_one_emission(self):
        raw = json.dumps(normal_result())
        with self.assertRaises(IntegrityError):
            extract_result(timestamped(raw + raw))

    def test_result_inside_multiline_array_is_not_top_level(self):
        raw = json.dumps(normal_result(), indent=2)
        with self.assertRaises(IntegrityError):
            extract_result(timestamped("[\n" + raw + "\n]"))

    def test_truncated_outer_array_cannot_expose_an_inner_result(self):
        with self.assertRaises(IntegrityError):
            extract_result(timestamped("[\n" + json.dumps(normal_result())))

    def test_truncated_outer_object_cannot_expose_an_inner_result(self):
        with self.assertRaises(IntegrityError):
            extract_result(timestamped('{"wrapped":\n' + json.dumps(normal_result())))

    def test_unconsumed_array_closer_after_result_is_rejected(self):
        with self.assertRaises(IntegrityError):
            extract_result(timestamped(json.dumps(normal_result()) + "\n]"))

    def test_unconsumed_object_closer_after_result_is_rejected(self):
        with self.assertRaises(IntegrityError):
            extract_result(timestamped(json.dumps(normal_result()) + "\n}"))

    def test_github_command_banner_is_not_a_json_array(self):
        raw = json.dumps(normal_result())
        log = timestamped("[command]/usr/bin/git status\n" + raw + "\n[command]/usr/bin/git version")
        self.assertEqual(extract_result(log).value, normal_result())

    def test_valid_result_preceded_by_truncated_native_emission_is_rejected(self):
        raw = json.dumps(normal_result())
        broken = '{"protocol":"local-native-pilot/2","status":'
        with self.assertRaises(IntegrityError):
            extract_result(timestamped(broken + "\n" + raw))

    def test_valid_result_followed_by_truncated_native_emission_is_rejected(self):
        raw = json.dumps(normal_result())
        broken = '{"protocol":"local-native-pilot/2"'
        with self.assertRaises(IntegrityError):
            extract_result(timestamped(raw + "\n" + broken))

    def test_valid_result_preceded_by_malformed_native_emission_is_rejected(self):
        raw = json.dumps(normal_result())
        broken = '{"protocol":"local-native-pilot/2","status" "inconclusive"}'
        with self.assertRaises(IntegrityError):
            extract_result(timestamped(broken + "\n" + raw))

    def test_valid_result_followed_by_malformed_native_emission_is_rejected(self):
        raw = json.dumps(normal_result())
        broken = '{"protocol":"local-native-pilot/2","status" "inconclusive"}'
        with self.assertRaises(IntegrityError):
            extract_result(timestamped(raw + "\n" + broken))

    def test_same_line_trailing_garbage_is_rejected(self):
        with self.assertRaises(IntegrityError):
            extract_result(timestamped(json.dumps(normal_result()) + " trailing garbage"))

    def test_escaped_protocol_key_cannot_hide_a_truncated_emission(self):
        raw = json.dumps(normal_result())
        broken = '{"pro\\u0074ocol":"local-native-pilot/2"'
        with self.assertRaises(IntegrityError):
            extract_result(timestamped(raw + "\n" + broken))

    def test_nonfinite_and_overflowing_json_numbers_fail(self):
        for literal in ("NaN", "Infinity", "-Infinity", "1e309"):
            raw = json.dumps(normal_result()).replace('"budget": 300.0', '"budget": ' + literal)
            with self.subTest(literal=literal), self.assertRaises(IntegrityError):
                extract_result(timestamped(raw))

    def test_wrong_wrapper_outcome_fails(self):
        result = normal_result()
        captured = extract_result(timestamped(json.dumps(result)))
        with self.assertRaises(IntegrityError):
            verify_archive(captured, json.dumps({"status":"observed_paired_pilot", "result":result}))

    def test_real_repaired_archives_and_all_eight_native_digests(self):
        count = 0
        for number, expected in ((2, 2), (4, 3), (5, 3)):
            text = (RESULTS / f"local-model-pilot-{number}.json").read_text()
            archive = strict_json(text)
            with self.subTest(pilot=number):
                self.assertEqual(changeset_count(archive["result"]), expected)
                captured = extract_result(timestamped(json.dumps(archive["result"], indent=2)))
                self.assertEqual(verify_archive(captured, text), expected)
            count += expected
        self.assertEqual(count, 8)

    def test_real_digest_breaks_when_only_300_float_becomes_int(self):
        archive = strict_json((RESULTS / "local-model-pilot-2.json").read_text())
        captured = extract_result(timestamped(json.dumps(archive["result"])))
        cs = archive["result"]["trusted_before_approval"]["proposals"][0]["changeset"]
        self.assertIs(type(cs["before"][0]["value"]), float)
        cs["before"][0]["value"] = 300
        with self.assertRaises(IntegrityError):
            changeset_count(archive["result"])
        with self.assertRaises(IntegrityError):
            verify_archive(captured, json.dumps(archive))

    def test_corrupted_digest_is_rejected_even_when_archive_matches_log(self):
        archive = strict_json((RESULTS / "local-model-pilot-5.json").read_text())
        archive["result"]["trusted_before_approval"]["proposals"][0]["changeset"]["payload_digest"] = "0" * 64
        with self.assertRaises(IntegrityError):
            extract_result(timestamped(json.dumps(archive["result"])))

    def test_capture_cli_never_overwrites_existing_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            log, output = root / "job.log", root / "result.json"
            raw = json.dumps(normal_result(), indent=2)
            log.write_text(timestamped(raw))
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main([str(log), "--output", str(output)]), 0)
                before = output.read_bytes()
                self.assertEqual(main([str(log), "--output", str(output)]), 1)
            self.assertEqual(output.read_bytes(), before)
            self.assertEqual(before, (raw + "\n").encode())


if __name__ == "__main__":
    unittest.main()
