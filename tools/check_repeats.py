"""Check repeated recordings of the demo scenarios the way `blueprint demo` checks one.

    python tools/check_repeats.py DIR [--json out.json]

DIR holds one folder per round (r01, r02, ...), each with <scenario>.kev and,
where the target wrote one, <scenario>.pidin, as demo/cockpit/cockpit-run.sh
leaves them. Every trace is checked against demo/cockpit/blueprint.yaml with
the expectations in demo/cockpit/scenarios.yaml: the verdict and the set of
failing checks must both match. Prints one line per scenario and exits 1 if
any run did not behave as expected. No times are printed.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

import yaml

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from blueprint import api, checks, contract, kev, snapshot  # noqa: E402

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "demo", "cockpit")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--json")
    args = ap.parse_args(argv)
    with open(os.path.join(BASE, "scenarios.yaml"), encoding="utf-8") as f:
        spec = yaml.safe_load(f)
    con = contract.load(os.path.join(BASE, spec["contract"]))
    con.also_ours += [p for p in spec.get("also_ours") or [] if p not in con.also_ours]
    rounds = sorted(d for d in os.listdir(args.dir) if os.path.isdir(os.path.join(args.dir, d)))
    runs, all_ok, events = [], True, 0
    print(f"{'scenario':<22}{'expected':<10}{'as expected':<13}checks seen")
    for sc in spec["scenarios"]:
        want = sc.get("checks") or []
        good, seen = 0, {}
        for r in rounds:
            path = os.path.join(args.dir, r, sc["name"] + ".kev")
            if not os.path.exists(path):
                continue
            trace = kev.read(path)
            events += len(trace.events)
            snap_path = api.stem(path) + ".pidin"
            snap = snapshot.load(snap_path) if os.path.exists(snap_path) else None
            findings, _ = checks.run(trace, con, snap)
            got_checks = sorted({f.check for f in findings if f.severity == checks.ERROR})
            got = "fail" if got_checks else "pass"
            ok = got == sc["expect"] and (not want or got_checks == sorted(want))
            good += ok
            key = ", ".join(got_checks) or "-"
            seen[key] = seen.get(key, 0) + 1
            runs.append({"round": r, "scenario": sc["name"], "expect": sc["expect"],
                         "got": got, "checks": got_checks, "as_expected": ok})
        n = sum(seen.values())
        all_ok &= good == n and n > 0
        detail = "; ".join(f"{k} x{v}" for k, v in sorted(seen.items(), key=lambda kv: -kv[1]))
        print(f"{sc['name']:<22}{sc['expect']:<10}{f'{good}/{n}':<13}{detail}")
    print(f"\n{len(runs)} runs in {len(rounds)} rounds, {events:,} events")
    print("all runs behaved as expected" if all_ok else "SOME RUNS DID NOT BEHAVE AS EXPECTED")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump({"rounds": len(rounds), "events": events, "runs": runs}, f, indent=1)
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
