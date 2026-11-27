#!/usr/bin/env python3
"""Black-box contract tests and focused RIFF release regression tests.

Usage: python test_validator.py --validator validate_delivery.py
Uses only the public contract and the advertised --json CLI response. WAVs are
constructed with struct, independently of the standard-library WAV reader.
All test data are temporary and synthetic.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest


_arguments = argparse.ArgumentParser(add_help=False)
_arguments.add_argument('--validator', type=Path, required=True)
_options, _remaining = _arguments.parse_known_args()
VALIDATOR = _options.validator.resolve()
sys.argv = [sys.argv[0], *_remaining]


def pcm_bytes(rate=8000, channels=1, width=16, frames=2000, *, missing=0, fmt=1):
    """Construct an ordinary RIFF/WAVE fixture from independent byte arithmetic."""
    frame_bytes = channels * (width // 8)
    declared_bytes = frames * frame_bytes
    payload = bytes(max(0, declared_bytes - missing))
    format_chunk = struct.pack('<HHIIHH', fmt, channels, rate,
                               rate * frame_bytes, frame_bytes, width)
    return (b'RIFF' + struct.pack('<I', 36 + declared_bytes) + b'WAVE'
            + b'fmt ' + struct.pack('<I', 16) + format_chunk
            + b'data' + struct.pack('<I', declared_bytes) + payload)


def base_contract():
    return {
        'schema_version': 1,
        'clips': [
            {'id': 'mono_clip', 'file': 'audio/mono_clip.wav',
             'sample_rate_hz': 8000, 'channels': 1, 'sample_width_bits': 16,
             'frame_count': 2000, 'duration_seconds': 0.25,
             'duration_tolerance_seconds': 0.000001},
            {'id': 'stereo_clip', 'file': 'audio/stereo_clip.wav',
             'sample_rate_hz': 16000, 'channels': 2, 'sample_width_bits': 16,
             'frame_count': 4000, 'duration_seconds': 0.25,
             'duration_tolerance_seconds': 0.000001},
        ],
    }


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='pcm-public-audit-')
        self.addCleanup(self.tmp.cleanup)
        self.parent = Path(self.tmp.name)
        self.root = self.parent / 'delivery'
        (self.root / 'audio').mkdir(parents=True)
        self.manifest = self.root / 'delivery.json'
        self.data = base_contract()
        self.write_audio()

    def write_audio(self):
        for clip in self.data['clips']:
            path = self.root / clip['file']
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(pcm_bytes(clip['sample_rate_hz'], clip['channels'],
                                      clip['sample_width_bits'], clip['frame_count']))

    def invoke(self, data=None, *, raw=None, forbidden=None):
        if raw is None:
            raw = json.dumps(self.data if data is None else data)
        if isinstance(raw, bytes):
            self.manifest.write_bytes(raw)
        else:
            self.manifest.write_text(raw, encoding='utf-8')
        command = [sys.executable, str(VALIDATOR), str(self.manifest), '--json']
        if forbidden is not None:
            # Runtime audit observes attempts to open the one outside sentinel.
            # It does not read or depend on the validator implementation.
            watcher = (
                'import os,runpy,sys\n'
                'target=os.path.realpath(sys.argv.pop(1))\n'
                'def audit(event,args):\n'
                ' if event=="open" and args and isinstance(args[0],(str,bytes)):\n'
                '  if os.path.realpath(os.fsdecode(args[0]))==target:\n'
                '   print("FORBIDDEN_OPEN_ATTEMPT",file=sys.stderr)\n'
                '   raise SystemExit(93)\n'
                'sys.addaudithook(audit)\n'
                'script=sys.argv.pop(1)\n'
                'sys.argv[0]=script\n'
                'runpy.run_path(script,run_name="__main__")\n'
            )
            command = [sys.executable, '-c', watcher, str(forbidden),
                       str(VALIDATOR), str(self.manifest), '--json']
        proc = subprocess.run(command, text=True, capture_output=True,
                              timeout=8, cwd=self.parent)
        self.assertNotIn('Traceback (most recent call last)', proc.stderr + proc.stdout)
        self.assertNotIn('FORBIDDEN_OPEN_ATTEMPT', proc.stderr + proc.stdout,
                         'Validator tried to open a path outside the delivery root')
        try:
            result = json.loads(proc.stdout)
        except json.JSONDecodeError:
            self.fail(f'Expected advertised JSON result, got {proc.stdout!r}; stderr={proc.stderr!r}')
        self.assertIs(type(result.get('passed')), bool)
        self.assertIs(type(result.get('clips_inspected')), int)
        self.assertIsInstance(result.get('issues'), list)
        return proc, result

    def accepts(self, **kwargs):
        proc, result = self.invoke(**kwargs)
        self.assertEqual(proc.returncode, 0, result)
        self.assertTrue(result['passed'], result)
        self.assertEqual(result['issues'], [], result)
        self.assertEqual(result['clips_inspected'], 2, result)
        return result

    def rejects(self, *, field=None, **kwargs):
        proc, result = self.invoke(**kwargs)
        self.assertNotEqual(proc.returncode, 0, result)
        self.assertFalse(result['passed'], result)
        self.assertTrue(result['issues'], result)
        for issue in result['issues']:
            self.assertTrue(str(issue.get('message', '')).strip(), issue)
        if field is not None:
            self.assertIn(field, json.dumps(result['issues']), result)
        return result

    def test_accepts_stated_fixture(self):
        self.accepts()

    def test_accepts_reordered_delivery(self):
        self.data['clips'].reverse()
        self.accepts()

    def test_accepts_all_supported_pcm_widths(self):
        for width in (8, 16, 24, 32):
            with self.subTest(width=width):
                self.data['clips'][0]['sample_width_bits'] = width
                self.write_audio()
                self.accepts()

    def test_accepts_zero_and_inclusive_decimal_tolerance(self):
        for duration, tolerance in ((0.25, 0), (0.249999, 0.000001),
                                    (0.250001, 0.000001), (0.2500005, 0.000001)):
            with self.subTest(duration=duration, tolerance=tolerance):
                self.data['clips'][0]['duration_seconds'] = duration
                self.data['clips'][0]['duration_tolerance_seconds'] = tolerance
                self.accepts()

    def test_accepts_noncanonical_valid_names(self):
        self.data['clips'][0]['id'] = 'a' + 'b' * 31
        self.data['clips'][0]['file'] = 'nested/VOICE.WAV'
        self.write_audio()
        self.accepts()

    def test_accepts_contained_symlink_to_unique_regular_file(self):
        (self.root / 'alias.wav').symlink_to(self.root / 'audio/mono_clip.wav')
        self.data['clips'][0]['file'] = 'alias.wav'
        self.accepts()

    def test_rejects_wrong_duration_and_just_outside_tolerance(self):
        for duration in (0.26, 0.249998999, 0.250001001):
            with self.subTest(duration=duration):
                self.data['clips'][0]['duration_seconds'] = duration
                self.rejects(field='duration')

    def test_rejects_wrong_frame_count_with_consistent_contract(self):
        self.data['clips'][0]['frame_count'] = 2001
        self.data['clips'][0]['duration_seconds'] = 0.250125
        self.rejects(field='frame_count')

    def test_rejects_each_audio_metadata_mismatch(self):
        variants = [('sample_rate_hz', 4000, 0.5), ('channels', 2, 0.25),
                    ('sample_width_bits', 24, 0.25)]
        for field, value, duration in variants:
            with self.subTest(field=field):
                data = base_contract()
                data['clips'][0][field] = value
                data['clips'][0]['duration_seconds'] = duration
                self.rejects(data=data, field=field)

    def test_rejects_boolean_for_every_numeric_field(self):
        data = base_contract()
        data['schema_version'] = True
        self.rejects(data=data, field='schema_version')
        numeric = ('sample_rate_hz', 'channels', 'sample_width_bits', 'frame_count',
                   'duration_seconds', 'duration_tolerance_seconds')
        for field in numeric:
            with self.subTest(field=field):
                data = base_contract()
                data['clips'][0][field] = True
                self.rejects(data=data, field=field)

    def test_rejects_numeric_strings_and_float_integer_fields(self):
        integer_fields = ('sample_rate_hz', 'channels', 'sample_width_bits', 'frame_count')
        for field in integer_fields:
            for convert in (str, float):
                with self.subTest(field=field, convert=convert.__name__):
                    data = base_contract()
                    data['clips'][0][field] = convert(data['clips'][0][field])
                    self.rejects(data=data, field=field)
        for value in ('1', 1.0, 2):
            data = base_contract()
            data['schema_version'] = value
            self.rejects(data=data, field='schema_version')

    def test_rejects_nonfinite_and_out_of_range_values(self):
        variants = [('duration_seconds', v) for v in (float('nan'), float('inf'),
                    -float('inf'), 0, -1, '0.25')]
        variants += [('duration_tolerance_seconds', v) for v in
                     (float('nan'), float('inf'), -float('inf'), -0.001, '0')]
        variants += [('sample_rate_hz', 0), ('channels', 0), ('frame_count', 0),
                     ('sample_rate_hz', -1), ('channels', -1), ('frame_count', -1),
                     ('sample_width_bits', 12)]
        for field, value in variants:
            with self.subTest(field=field, value=value):
                data = base_contract()
                data['clips'][0][field] = value
                self.rejects(data=data)

    def test_rejects_duplicate_ids_and_resolved_paths(self):
        data = base_contract()
        data['clips'][1]['id'] = data['clips'][0]['id']
        self.rejects(data=data)
        data = base_contract()
        data['clips'][1] = dict(data['clips'][0], id='different')
        self.rejects(data=data)
        (self.root / 'alias.wav').symlink_to(self.root / 'audio/mono_clip.wav')
        data['clips'][1]['file'] = 'alias.wav'
        self.rejects(data=data)

    def test_rejects_invalid_id_grammar(self):
        for value in ('', 'Upper', 'a space', 'a/b', '1abc', 'é', 'a' * 33, None, True):
            with self.subTest(value=value):
                data = base_contract()
                data['clips'][0]['id'] = value
                self.rejects(data=data, field='id')

    def test_rejects_missing_unknown_and_wrong_structure_fields(self):
        for field in base_contract()['clips'][0]:
            with self.subTest(missing_clip_field=field):
                data = base_contract()
                del data['clips'][0][field]
                self.rejects(data=data)
        for field in ('schema_version', 'clips'):
            data = base_contract()
            del data[field]
            self.rejects(data=data)
        data = base_contract()
        data['extra'] = 1
        self.rejects(data=data)
        data = base_contract()
        data['clips'][0]['extra'] = 1
        self.rejects(data=data)
        for data in ([], None, {'schema_version': 1, 'clips': []},
                     {'schema_version': 1, 'clips': {}},
                     {'schema_version': 1, 'clips': [None, None]}):
            self.rejects(data=data, raw=json.dumps(data))
        data = base_contract()
        data['clips'].pop()
        self.rejects(data=data)
        data = base_contract()
        data['clips'].append(dict(data['clips'][0], id='third'))
        self.rejects(data=data)

    def test_rejects_duplicate_json_keys_and_malformed_utf8_json(self):
        original = json.dumps(base_contract())
        duplicate_top = original.replace('"schema_version": 1',
                                        '"schema_version": 1, "schema_version": 1', 1)
        duplicate_nested = original.replace('"id": "mono_clip"',
                                            '"id": "mono_clip", "id": "mono_clip"', 1)
        for raw in (duplicate_top, duplicate_nested, '{', '{"schema_version":1,}',
                    b'\xff\xfeinvalid'):
            with self.subTest(raw=repr(raw)[:80]):
                self.rejects(raw=raw)

    def test_rejects_forbidden_path_forms(self):
        outside = self.parent / 'outside.wav'
        outside.write_bytes(pcm_bytes())
        bad_paths = ('../outside.wav', str(outside), 'C:/outside.wav', 'C:outside.wav',
                     'audio\\mono_clip.wav', 'audio//mono_clip.wav',
                     'audio/./mono_clip.wav', './audio/mono_clip.wav',
                     'audio/../audio/mono_clip.wav', '', 'audio/mono_clip.mp3', None, True)
        for value in bad_paths:
            with self.subTest(path=value):
                data = base_contract()
                data['clips'][0]['file'] = value
                self.rejects(data=data, forbidden=outside)

    def test_rejects_outside_symlink_without_opening_target(self):
        outside = self.parent / 'outside.wav'
        outside.write_bytes(pcm_bytes())
        (self.root / 'escape.wav').symlink_to(outside)
        self.data['clips'][0]['file'] = 'escape.wav'
        self.rejects(forbidden=outside)

    def test_rejects_missing_file_and_directory(self):
        self.data['clips'][0]['file'] = 'audio/absent.wav'
        self.rejects()
        (self.root / 'audio/directory.wav').mkdir()
        self.data['clips'][0]['file'] = 'audio/directory.wav'
        self.rejects()

    def test_rejects_truncated_frame_payload(self):
        path = self.root / 'audio/mono_clip.wav'
        for missing in (1, 2, 3999, 4000):
            with self.subTest(missing=missing):
                path.write_bytes(pcm_bytes(missing=missing))
                self.rejects()

    def test_rejects_malformed_and_non_pcm_wav(self):
        path = self.root / 'audio/mono_clip.wav'
        for payload in (b'', b'not a wav file', b'RIFF\x00\x00\x00\x00WAVE',
                        pcm_bytes(fmt=3)):
            with self.subTest(payload=repr(payload[:16])):
                path.write_bytes(payload)
                self.rejects()

    def test_out_of_range_decimal_tokens_report_validation_failure(self):
        raw = json.dumps(base_contract())
        for token in ('1e999999999999999999999999999999999',
                      '-1e999999999999999999999999999999999',
                      '1e-999999999999999999999999999999999'):
            with self.subTest(token=token):
                result = self.rejects(raw=raw.replace('0.25', token, 1))
                self.assertEqual(result['clips_inspected'], 0)
                self.assertEqual(result['issues'][0]['field'], 'contract')

    def test_integer_pcm_encoding_is_explicit(self):
        # Newer Python wave versions can decode IEEE float with comptype NONE.
        # The delivery contract still accepts only ordinary integer PCM tag 1.
        path = self.root / 'audio/mono_clip.wav'
        for width in (16, 32):
            with self.subTest(format_tag=3, width=width):
                self.data['clips'][0]['sample_width_bits'] = width
                path.write_bytes(pcm_bytes(width=width, fmt=3))
                result = self.rejects()
                self.assertTrue(any(issue['clip'] == 'mono_clip' for issue in result['issues']))

    def test_reports_problems_in_both_inspectable_clips(self):
        self.data['clips'][0]['channels'] = 2
        self.data['clips'][1]['channels'] = 1
        result = self.rejects()
        report = json.dumps(result['issues'])
        self.assertIn('mono_clip', report)
        self.assertIn('stereo_clip', report)
        self.assertEqual(result['clips_inspected'], 2)

    def test_continues_after_one_malformed_wav(self):
        (self.root / 'audio/mono_clip.wav').write_bytes(b'not a wav')
        self.data['clips'][1]['channels'] = 1
        result = self.rejects()
        report = json.dumps(result['issues'])
        self.assertIn('mono_clip', report)
        self.assertIn('stereo_clip', report)
        self.assertGreaterEqual(result['clips_inspected'], 1)

    def test_riff_rejects_raw_width_rounded_by_wave(self):
        audio = bytearray(pcm_bytes())
        struct.pack_into('<H', audio, 34, 15)  # fmt bits per sample
        (self.root / 'audio/mono_clip.wav').write_bytes(audio)
        result = self.rejects(field='sample_width_bits')
        self.assertEqual(result['clips_inspected'], 2)

    def test_riff_rejects_missing_data_byte_after_complete_frames(self):
        audio = bytearray(pcm_bytes())
        struct.pack_into('<I', audio, 4, len(audio) - 8 + 2)  # extra data byte and pad
        struct.pack_into('<I', audio, 40, 4001)  # data size
        (self.root / 'audio/mono_clip.wav').write_bytes(audio)
        result = self.rejects(field='payload')
        self.assertTrue(any('only 4000' in issue['message'] for issue in result['issues']), result)

    def test_riff_rejects_data_claim_past_riff_boundary(self):
        audio = bytearray(pcm_bytes())
        struct.pack_into('<I', audio, 40, 4001)
        audio.extend(b'\x00\x00')  # bytes outside the declared RIFF extent
        (self.root / 'audio/mono_clip.wav').write_bytes(audio)
        result = self.rejects(field='payload')
        self.assertTrue(any('only 4000' in issue['message'] for issue in result['issues']), result)

    def test_riff_rejects_data_that_does_not_align_to_pcm_frames(self):
        audio = bytearray(pcm_bytes())
        struct.pack_into('<I', audio, 4, len(audio) - 8 + 2)
        struct.pack_into('<I', audio, 40, 4001)
        audio.extend(b'\x00\x00')  # the extra payload byte and its pad are both present
        (self.root / 'audio/mono_clip.wav').write_bytes(audio)
        result = self.rejects(field='payload')
        self.assertTrue(any('whole PCM frames' in issue['message'] for issue in result['issues']), result)

    def test_riff_accepts_odd_8_bit_data_and_padded_ancillary_chunks(self):
        self.data['clips'][0].update(sample_width_bits=8, frame_count=2001,
                                     duration_seconds=0.250125)
        audio = pcm_bytes(rate=8000, width=8, frames=2001)
        junk = b'JUNK' + struct.pack('<I', 3) + b'abc\x00'
        chunks = junk + audio[12:36] + junk + audio[36:] + b'\x00' + junk
        padded = b'RIFF' + struct.pack('<I', 4 + len(chunks)) + b'WAVE' + chunks
        for name, payload in (('padded with ancillary chunks', padded),
                              ('unpadded terminal data', audio)):
            with self.subTest(name=name):
                (self.root / 'audio/mono_clip.wav').write_bytes(payload)
                self.accepts()


if __name__ == '__main__':
    unittest.main(verbosity=2)
