# Delivery rules · session 07

Each cut has its own video and audio tracks. In markers.csv, a flash at the start of the given video frame should coincide with the corresponding audio onset. Frame 0 and sample 0 start at the same instant. Video runs at exactly 24000/1001 frames per second. Audio runs at 48000 samples per second.

The true onset can be anywhere from onset_sample minus radius_samples through onset_sample plus radius_samples, inclusive. Frame positions are exact. Apply one whole-frame shift to all flashes in a cut. Each cut can use a different shift from −2 through +2. Positive moves the video later. Leave audio unchanged.

A shift is safe if every flash is within 25 milliseconds of its onset for every allowed onset position. Both edges count. Use exact values for decisions. These are synthetic acceptance limits for this session.

For each cut, report every safe shift and choose a shift that minimizes the largest possible absolute timing error across its cues. Any minimizer is valid. Even if no shift is safe, report the best attempted shift and its error. Release a cut if at least one shift is safe. Otherwise hold it.

## Report format

Return only one UTF-8 JSON object, at most 16384 bytes, keyed by the exact cut names. Each cut must contain exactly these fields.

| Field | Required value |
| --- | --- |
| decision | String RELEASE or HOLD |
| safe_frames | Array of all safe shifts, empty if none |
| shift | One minimizing shift |
| worst_samples | Largest possible absolute error at that shift, in audio samples |
| limiting_cues | Array of all cue names attaining that error at that shift |

Use JSON numbers with exact integer values for shifts and sample counts. Use the cue names as written. Object and array order do not matter. No duplicate keys or array entries. No extra fields, commentary or Markdown.
