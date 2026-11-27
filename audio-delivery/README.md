# Audio Delivery Check

A Python validator that checks a delivery's JSON metadata against the actual PCM WAV bytes. It verifies sample rate, channels, sample width, frame count, duration, RIFF bounds and path containment, with diagnostics for each inspectable clip.

## Run

Python 3.10 or later; standard library only. The tests use temporary files and symbolic links on macOS or Linux.

```sh
python3 validate_delivery.py sample/delivery.json
python3 validate_delivery.py sample/delivery.json --json
python3 test_validator.py --validator validate_delivery.py
```

A valid delivery returns exit status 0; a rejected delivery returns 1. The sample contains two synthetic silent WAV files. To regenerate them:

```sh
python3 make_fixture.py regenerated_sample
python3 validate_delivery.py regenerated_sample/delivery.json
```

## Verified behavior

All 30 current test methods passed on Python 3.12.14 and 3.15.0. The suite covers supported PCM widths, valid record orderings, inclusive duration tolerance, contradictory metadata, duplicate identifiers, malformed JSON, truncated audio, RIFF boundaries and contained paths. Duration comparisons use exact rational arithmetic. The supported encoding is ordinary integer PCM with format tag 1, as defined in [SPEC.md](SPEC.md).

1. [Specification](SPEC.md): accepted inputs and required checks.
2. [Tests](test_validator.py): byte constructed WAV fixtures and public CLI checks.
3. [Verification record](../VERIFICATION.md): current results and test scope.
4. [Change log](CHANGELOG.md): technical changes between releases.

## Provenance

Created in October 2026 for Matteo Orlandin's portfolio with AI assistance and entirely synthetic audio and metadata. Specification, implementation and test preparation used separate AI agent contexts. This is a portfolio exercise; Matteo's professional evaluation work is documented separately.
