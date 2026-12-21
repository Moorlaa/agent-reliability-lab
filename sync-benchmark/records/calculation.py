import csv
import json
from collections import defaultdict

cuts = defaultdict(list)
with open('markers.csv', newline='', encoding='utf-8') as file:
    for row in csv.DictReader(file):
        cuts[row['cut']].append((row['cue'], int(row['frame']), int(row['onset_sample']), int(row['radius_samples'])))
report = {}
for cut, cues in cuts.items():
    errors = {}
    for shift in range(-2, 3):
        errors[shift] = [(cue, abs((frame + shift) * 2002 - onset) + radius) for cue, frame, onset, radius in cues]
    worst = {shift: max(error for _, error in values) for shift, values in errors.items()}
    best = min(worst, key=worst.get)
    safe = [shift for shift, error in worst.items() if error <= 1200]
    report[cut] = dict(decision='RELEASE' if safe else 'HOLD', safe_frames=safe, shift=best, worst_samples=worst[best], limiting_cues=[cue for cue, error in errors[best] if error == worst[best]])
print(json.dumps(report, ensure_ascii=False))
