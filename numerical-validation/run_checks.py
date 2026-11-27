"""Execute reproducible local checks. This does not call or evaluate any AI model."""
from __future__ import annotations
from copy import deepcopy
from fractions import Fraction
from itertools import permutations, product
import json
import math
from pathlib import Path
from grader import evaluate, evaluate_text, loads, reference

ROOT = Path(__file__).resolve().parent

def exact_reference(source):
    # Analytic interval integral with rational arithmetic; not a second reviewer.
    answer = {}
    for device in source["devices"]:
        energy = Fraction(0)
        points = device["samples"]
        for i in range(len(points)-1):
            t0, p0 = map(Fraction, points[i])
            t1, p1 = map(Fraction, points[i+1])
            dt = t1-t0
            slope = (p1-p0)/dt
            energy += p0*dt + slope*dt*dt/2
        answer[device["id"]] = energy/3600
    return answer

def candidate(expected, order, units):
    factors = {"Wh": 1., "kWh": 1000., "J": 1./3600.}
    return {"energies": [{"device": key, "value": expected[key]/factors[unit], "unit": unit}
                         for key, unit in zip(order, units)],
            "total": {"value": math.fsum(expected.values()), "unit": "Wh"}}

def main():
    source = loads((ROOT/"inputs.json").read_text())
    expected = reference(source)
    exact = exact_reference(source)
    arithmetic_checks = {k: math.isclose(expected[k], float(exact[k]), rel_tol=1e-13, abs_tol=1e-13)
                         for k in expected}
    base = candidate(expected, tuple(expected), ["Wh"]*len(expected))
    (ROOT/"example_valid.json").write_text(json.dumps(base, indent=2)+"\n")
    valid = []
    for order in permutations(expected):
        for units in product(("Wh", "kWh", "J"), repeat=len(expected)):
            c = candidate(expected, order, units)
            valid.append({"name": "/".join(order)+":"+"/".join(units),
                          "accepted": evaluate(c, expected)["pass"]})
    for unit, factor in [("kWh",1000.), ("J",1./3600.)]:
        c=deepcopy(base); c["total"]={"value":base["total"]["value"]/factor,"unit":unit}
        valid.append({"name":"total-unit-"+unit,"accepted":evaluate(c,expected)["pass"]})
    c=deepcopy(base); c["note"]="An unscored explanation can be worded freely."
    valid.append({"name":"free-note","accepted":evaluate(c,expected)["pass"]})
    c=deepcopy(base); c["energies"][0]["value"] += 0.2e-9
    valid.append({"name":"inside-numeric-tolerance","accepted":evaluate(c,expected)["pass"]})
    bad=[]
    def add(name, change):
        c=deepcopy(base); change(c); bad.append((name,c))
    def swap(c):
        a,b=c["energies"][:2]; a["value"],b["value"]=b["value"],a["value"]
    add("values-attached-to-wrong-devices",swap)
    add("missing-device",lambda c:c["energies"].pop())
    add("duplicate-device",lambda c:c["energies"].append(deepcopy(c["energies"][0])))
    add("unknown-device",lambda c:c["energies"][0].update(device="unknown"))
    add("wrong-total",lambda c:c["total"].update(value=999))
    add("wrong-device-energy",lambda c:c["energies"][0].update(value=999))
    add("boolean-in-place-of-number",lambda c:c["energies"][0].update(value=True))
    add("nan-value",lambda c:c["energies"][0].update(value=float("nan")))
    add("infinite-value",lambda c:c["energies"][0].update(value=float("inf")))
    add("negative-energy",lambda c:c["energies"][0].update(value=-1))
    add("unsupported-unit",lambda c:c["energies"][0].update(unit="W"))
    add("number-as-string",lambda c:c["energies"][0].update(value=str(c["energies"][0]["value"])))
    add("missing-total",lambda c:c.pop("total"))
    add("extra-top-level-field",lambda c:c.update(alternative_answer=base))
    add("empty-energy-list",lambda c:c.update(energies=[]))
    add("energies-wrong-type",lambda c:c.update(energies={}))
    add("missing-row-unit",lambda c:c["energies"][0].pop("unit"))
    add("total-null",lambda c:c.update(total=None))
    add("extra-row-field",lambda c:c["energies"][0].update(guess=1))
    add("note-wrong-type",lambda c:c.update(note=123))
    add("outside-numeric-tolerance",lambda c:c["energies"][0].update(value=c["energies"][0]["value"]+1e-6))
    invalid=[]
    for name,c in bad:
        outcome=evaluate(c,expected)
        invalid.append({"name":name,"rejected":not outcome["pass"],"errors":outcome["errors"]})
    text=json.dumps(base)
    duplicate=text[:-1]+', "total": '+json.dumps(base["total"])+"}"
    for name,raw in [("duplicate-json-key",duplicate),("invalid-json","{"),("nonstandard-NaN-token",text.replace(str(base["energies"][0]["value"]),"NaN",1))]:
        outcome=evaluate_text(raw,expected)
        invalid.append({"name":name,"rejected":not outcome["pass"],"errors":outcome["errors"]})
    swapped=deepcopy(base); swap(swapped)
    (ROOT/"example_invalid.json").write_text(json.dumps(swapped,indent=2)+"\n")
    baseline_accepts=math.isclose(swapped["total"]["value"],sum(expected.values()),rel_tol=1e-9)
    report={"scope":"Synthetic local evaluator checks; not model benchmarks or external certification.",
            "ai_assisted_authorship":True,"independent_review":False,"models_run":0,
            "reference_agreement":arithmetic_checks,
            "valid_cases":len(valid),"valid_accepted":sum(x["accepted"] for x in valid),
            "invalid_cases":len(invalid),"invalid_rejected":sum(x["rejected"] for x in invalid),
            "total_only_baseline_accepts_swapped_values":baseline_accepts,
            "strict_grader_rejects_swapped_values":not evaluate(swapped,expected)["pass"],
            "valid_details":valid,"invalid_details":invalid}
    report["suite_pass"]=all(arithmetic_checks.values()) and all(x["accepted"] for x in valid) and all(x["rejected"] for x in invalid) and baseline_accepts
    (ROOT/"results.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k not in ("valid_details","invalid_details")},indent=2))
    return 0 if report["suite_pass"] else 1

if __name__=="__main__":
    raise SystemExit(main())
