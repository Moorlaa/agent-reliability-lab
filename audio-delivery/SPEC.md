# PCM delivery check: public demonstration specification

## Purpose and provenance

This is a new, small, AI assisted public work sample. It demonstrates how to turn a delivery requirement into a reproducible file check using only the Python standard library. It is not a historical client project, a model benchmark or evidence of model performance. All audio and delivery metadata are synthetic and created specifically for this demonstration.

## Deliverable

A command line validator receives the path to `delivery.json`, inspects the two WAV files it names and produces a readable result for the complete delivery. A failed check must identify the affected clip or contract field and explain the mismatch. The command must return a nonzero exit status if any required check fails. Invalid files and malformed metadata must be reported as validation failures, not as uncaught exceptions.

The directory containing `delivery.json` is the delivery root. No installed packages, network access, model calls or audio playback are needed.

## Contract format

The contract is UTF-8 JSON with exactly two top level fields:

1. `schema_version`: the integer `1`.
2. `clips`: a list containing exactly two clip objects.

Each clip object has exactly the following fields:

| Field | Required value type and meaning |
|---|---|
| `id` | Unique string matching `[a-z][a-z0-9_-]{0,31}`. |
| `file` | Nonempty relative file path using `/` separators and ending in `.wav`, case insensitively. |
| `sample_rate_hz` | Positive integer sample rate. |
| `channels` | Positive integer channel count. |
| `sample_width_bits` | Integer PCM width, one of `8`, `16`, `24` or `32`. |
| `frame_count` | Positive integer number of audio frames. A frame contains one sample for each channel. |
| `duration_seconds` | Finite positive number. |
| `duration_tolerance_seconds` | Finite nonnegative number representing an absolute tolerance in seconds. |

Boolean values are invalid for every numeric field, including `schema_version`. Strings must not be coerced to numbers. Reject NaN, positive or negative infinity, duplicate JSON object keys, missing fields, unknown fields and values of the wrong type. Clip identifiers and resolved file paths must each be unique across the delivery.

A permitted file path must be relative and contained within the delivery root. Reject absolute paths, drive prefixed paths, backslashes, empty path components, `.` or `..` components, and symlink resolution that escapes the delivery root. The resolved target must be an existing regular file. Validation must not open a path outside the delivery root.

## Audio checks

Each named file must be readable as uncompressed PCM WAV by the Python standard library. For this demonstration, support ordinary integer PCM WAV; handling every WAV extension or encoding is outside scope.

For each clip:

1. Compare the WAV sample rate, channel count, sample width in bits and frame count with the respective contract fields using exact integer equality. Take the width in bits from the WAV format chunk.
2. Confirm that the byte count declared by the first data chunk fits inside RIFF and file bounds and divides into whole PCM frames. Read the PCM frame payload and confirm that the number of bytes present matches the WAV frame count multiplied by its channel count and sample width in bytes. A truncated frame payload is a failure even if its header declares the required frame count.
3. Derive duration from the WAV frame count divided by the WAV sample rate. Accept the contract duration comparison only when the absolute difference is less than or equal to `duration_tolerance_seconds`.
4. Independently check that the contract's declared frame count divided by its declared sample rate agrees with its declared duration under the same tolerance. This identifies contradictory delivery metadata.

A discrepancy in one clip must not suppress useful checks for the other clip when it remains possible to inspect it. The final result must state the number of clips inspected and the unresolved or failed checks. A missing or malformed contract may stop inspection because it does not define a valid delivery.

## Exactly two synthetic fixtures

Create these files from scratch as ordinary little endian, signed 16 bit PCM WAV. All sample values are zero. The silence is intentional: this work sample checks delivery structure, not signal quality.

| ID | Relative file | Sample rate | Channels | Width | Frames | Declared duration | Absolute duration tolerance |
|---|---|---:|---:|---:|---:|---:|---:|
| `mono_clip` | `audio/mono_clip.wav` | 8000 Hz | 1 | 16 bits | 2000 | 0.25 seconds | 0.000001 seconds |
| `stereo_clip` | `audio/stereo_clip.wav` | 16000 Hz | 2 | 16 bits | 4000 | 0.25 seconds | 0.000001 seconds |

The accompanying contract is:

```json
{
  "schema_version": 1,
  "clips": [
    {
      "id": "mono_clip",
      "file": "audio/mono_clip.wav",
      "sample_rate_hz": 8000,
      "channels": 1,
      "sample_width_bits": 16,
      "frame_count": 2000,
      "duration_seconds": 0.25,
      "duration_tolerance_seconds": 0.000001
    },
    {
      "id": "stereo_clip",
      "file": "audio/stereo_clip.wav",
      "sample_rate_hz": 16000,
      "channels": 2,
      "sample_width_bits": 16,
      "frame_count": 4000,
      "duration_seconds": 0.25,
      "duration_tolerance_seconds": 0.000001
    }
  ]
}
```

These are the only shipped audio fixtures. Any robustness checks may create temporary variants locally; they must not be presented as historical results or as additional real world examples.

## Public limitations

1. The validator checks the stated delivery contract and a limited PCM WAV surface. It does not establish artistic quality, perceptual fidelity, loudness suitability, absence of distortion or correctness of any musical content.
2. Silent synthetic fixtures do not demonstrate DSP estimation accuracy or real world audio performance.
3. Path containment checks do not make this a general security sandbox. Do not claim safety against concurrent filesystem changes, arbitrary hostile binaries or resource exhaustion attacks.
4. Passing the checks does not certify every detail of the RIFF/WAV specification. This demonstration is not a complete media conformance suite.
5. The raw checks cover the format width and the first data payload. The scan follows padding of preceding chunks and permits complete odd length terminal data without a pad for compatibility with Python's `wave` writer.
6. Results describe only the exact files and checks that were actually executed. Test coverage is not a calibrated error probability or a guarantee of correctness.
7. The specification, implementation and testing contributions must be identified accurately. This sample was created with AI assistance for the portfolio and must not be presented as an earlier production deployment or as entirely unaided development.
