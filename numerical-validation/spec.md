# Verification Lab: public synthetic specification

Integrate power over time for each device in `inputs.json`. Power changes
linearly between consecutive samples. Time is in seconds and power in watts.
Do not estimate values beyond the supplied intervals.

Return JSON with `energies` (a list) and `total` (an object). Each `energies`
entry contains exactly `device`, `value` and `unit`; `total` contains exactly
`value` and `unit`. Include each device exactly once. Row order is unrestricted.
Allowed units are `Wh`, `kWh` and `J`. Each `value` is a finite, nonnegative JSON
number; booleans and numeric strings are invalid. One optional top-level `note`
string is permitted and is unscored. Other keys and duplicate JSON object keys
are invalid.

Compare energies after converting to Wh. The absolute difference must be no
greater than the maximum of 1e-9 Wh and 1e-9 times the larger magnitude of the
two compared values. This precision is for a small synthetic numerical exercise,
not physical measurements with uncertainty. The submitted total must match both
the reference total and the sum of the submitted device energies within the same
tolerance.

Evaluation covers only these numerical and structural properties. It does not
evaluate prose, interfaces, visual quality, language models or work processes.

This is an English translation of the supplied synthetic specification. The
contract and data are unchanged.
