# Changelog

## Distribution revision

Two synthetic WAV variants passed the original validator incorrectly. Python's `wave` reader rounded a format chunk's declared 15 bits per sample to a two-byte sample width. In a separate variant, the data chunk declared 4,001 bytes with 4,000 available. The reader exposed 2,000 complete frames, concealing the missing byte from the original check.

The revised validator compares the manifest width with the raw format declaration. It checks that all declared data bytes are available within the RIFF and file boundaries and that their count divides into complete PCM frames. It still uses Python's standard-library `wave` reader to read the samples.

The scan follows padding of chunks preceding the first data chunk. Its scope ends at the first data payload and it accepts complete odd-length terminal data without a pad, as emitted by Python's `wave` writer. Full WAV conformance, including other header fields and trailing chunks, is outside scope.

All 23 original test methods and five focused RIFF regression methods passed on Linux with Python 3.12.14. The two shipped silent WAV files passed their delivery check. See [VALIDATION.md](VALIDATION.md) for the execution record.

## 2026-11-27: explicit integer PCM encoding

A fresh macOS run passed the original 28 methods on Python 3.12.14 but failed
the format-tag-3 subcase on Python 3.15.0. That runtime can decode IEEE float
while returning `NONE` from `getcomptype()`. The raw RIFF reader now requires
ordinary integer PCM format tag 1. One new method checks tag 3 at 16 and 32 bits.
The revised 29-method suite passes on both runtimes. This change applies only
to the public portfolio copy; the original archive was preserved.

## 2026-11-27: decimal parsing diagnostics

Out-of-range decimal tokens now produce the structured contract diagnostic.
A public CLI regression checks positive and negative out-of-range exponents.
The current suite contains 30 test methods.
