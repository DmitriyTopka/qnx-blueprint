"""Compare Blueprint's parser with QNX traceprinter on every trace in the repository.

Each trace sits next to its traceprinter -f printout in tests/data/traceprinter/.
No QNX target or SDP is needed: the printouts were made once and are kept here.

    python tools/check_traceprinter.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from blueprint.tpcompare import compare  # noqa: E402

TP = "tests/data/traceprinter"
COCKPIT = ["backdoor", "camera-dies-fixed", "camera-dies", "camera-hang-fixed", "camera-hang-late",
           "camera-hang", "deadlock-late", "deadlock", "ok-late", "ok", "prio-inversion-fixed",
           "prio-inversion", "resmgr-backdoor", "resmgr-ok", "slow-reply"]

PAIRS = [(f"demo/cockpit/traces/{n}.kev", f"{TP}/{n}.tp.gz") for n in COCKPIT]
PAIRS += [(f"tests/data/aarch64/{n}.kev", f"{TP}/aarch64-{n}.tp.gz")
          for n in ["deadlock", "ok", "prio-inversion", "resmgr-backdoor"]]
PAIRS += [("tests/data/cockpit_fast_ok.kev", f"{TP}/cockpit_fast_ok.tp.gz"),
          ("demo/stock/stock.kev", f"{TP}/stock.tp.gz")]
PAIRS += [(f"tests/data/secure/x86_64/{n}.kev.gz", f"{TP}/secure-x86_64-{n}.tp.gz")
          for n in ["ok", "backdoor", "resmgr-backdoor"]]
PAIRS += [("tests/data/secure/aarch64/backdoor.kev.gz", f"{TP}/secure-aarch64-backdoor.tp.gz")]


def main() -> int:
    os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    events = details = bad = 0
    for kev, tp in PAIRS:
        r = compare(kev, tp)
        ok = not (r["missing_in_blueprint"] or r["extra_in_blueprint"] or r["detail_mismatches"])
        bad += not ok
        events += r["traceprinter_events"]
        details += r["details_checked"]
        print(f"{'MATCH' if ok else 'DIFFERENT':9} {r['traceprinter_events']:7} {r['details_checked']:7}  {kev}")
    print(f"\n{len(PAIRS)} traces, {events:,} events, {details:,} compared in detail, {bad} different")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
