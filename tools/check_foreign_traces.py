"""Run Blueprint on healthy QNX traces that five other public projects recorded.

The traces are not kept here: they are fetched from each project at a pinned
commit and checked against their SHA-256 before use. Nothing fetched is run.

    python tools/check_foreign_traces.py [cache-dir]

For each trace, three runs (see docs/FOREIGN_TRACES.md):
  open     a contract that allows every path the trace shows, so only the checks
           that need no design run (wait cycles, stuck replies, trace loss)
  own      `blueprint init --all` on the trace, then `check` on the same trace
  other    for rmw_qnx, the draft from one run checked against another run
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
from blueprint import ipc, kev  # noqa: E402

TRACES = [
    ("Aschenbath/kevscope", "a64024ef7d6f823a08df723eb1e6a017caf547b7", "tests/data/inherit.kev", "5bb1c3f0b68fcfe016cebb7eeaeb4bc2ca3e1b01f5256541fcad898dd0f7056e"),
    ("Aschenbath/kevscope", "a64024ef7d6f823a08df723eb1e6a017caf547b7", "tests/data/ipc-inherit.kev", "4160bb3c3b78ed3b7d6053c2380b74dbf92c93304e6a149081fa68bcaf3233d6"),
    ("Aschenbath/kevscope", "a64024ef7d6f823a08df723eb1e6a017caf547b7", "tests/data/mutex-inherit.kev", "cdd2bbdb197e526beab7ef450902c73216d5bd2db6b31ca08c774458e7b7e62e"),
    ("chinesepowered/hack-qnx-latencylens", "d55afe5cc19af3ac7f6f9b0a02483de5af5d0215", "demo/traces/fixed.kev", "de56cb73529758be4cabd6cdd347e2ff274dc90aa4c29dc835c6aefb379970b3"),
    ("chinesepowered/hack-qnx-latencylens", "d55afe5cc19af3ac7f6f9b0a02483de5af5d0215", "samples/traces/baseline.kev", "0cb4d7414a4c7e3068eb34a7e50ee468039c8c71d1b770744522e58059f1b6d3"),
    ("chinesepowered/hack-qnx-latencylens", "d55afe5cc19af3ac7f6f9b0a02483de5af5d0215", "samples/traces/inversion-fixed.kev", "5fc90df2ace5639db52b12fa5a72e0a486b3d676eb4103f44ae90a3dd8e6da3a"),
    ("jajanb923-netizen/qnx-trace-lens", "e3906f1faf866e257de389c8a4a04b837f3da968", "traces-real/trace-1cpu-pi.kev", "ac4dd67ff1763fe884feb6f9407f7c225b0e7dae00f6b6f556b4ffc156faee10"),
    ("Marc-Dvci/rmw_qnx", "ef782629137fc2d2c0ab6d734c8e96555c03747d", "results/trace-ros2-20261107-053447/rmw_qnx.kev", "92bd754ada1a15478dc0f723ff445bea6fb91f3fcf8f232875a5396f6bc2edcd"),
    ("Marc-Dvci/rmw_qnx", "ef782629137fc2d2c0ab6d734c8e96555c03747d", "results/trace-ros2-20261107-063419/rmw_qnx.kev", "ef4bfe387fbd59872b22d5ae25068251d79cce08313f32befcd987e387848d81"),
    ("Marc-Dvci/rmw_qnx", "ef782629137fc2d2c0ab6d734c8e96555c03747d", "results/trace-ros2-20261107-080641/rmw_qnx.kev", "8ac1c664bfd5b5c78019eed91e7f88cc2a5e8c3baa54aa40ee98b5e6326a60fc"),
    ("mevlanayalcin/qtraceguard-qnx8", "1b54adbbf523754937b02d4f025a3fac6d55c96a", "samples/qnx8_live/qnx8_healthy.kev", "d0bfa60a4c43bb5f1de2349ac8281b8528da318e4c30e9c63ba757c67ba44d01"),
]
RMW = [7, 8, 9]   # three runs of the same system, by index in TRACES


def fetch(cache, repo, commit, path, sha):
    local = os.path.join(cache, sha[:16] + ".kev")
    if not os.path.exists(local):
        url = f"https://raw.githubusercontent.com/{repo}/{commit}/{path}"
        with urllib.request.urlopen(url, timeout=60) as r, open(local + ".part", "wb") as f:
            f.write(r.read())
        os.replace(local + ".part", local)
    with open(local, "rb") as f:
        got = hashlib.sha256(f.read()).hexdigest()
    if got != sha:
        raise SystemExit(f"{repo}/{path}: SHA-256 {got} is not the pinned {sha}")
    return local


def bp(*args):
    return subprocess.run([sys.executable, "-m", "blueprint", *args], cwd=ROOT,
                          capture_output=True, text=True).returncode


def open_contract(trace, out):
    model = ipc.build(kev.read(trace))
    procs, allow = set(), set()
    for tx in model.transactions:
        if tx.server_pid is None:
            continue
        c, s = model.name(tx.client_pid), model.name(tx.server_pid)
        procs |= {c, s}
        allow.add(f"{c} -> {s}")
    with open(out, "w") as f:
        f.write(f"system: open\nprocesses: {json.dumps(sorted(procs))}\nallow:\n")
        f.writelines(f"  - {json.dumps(a)}\n" for a in sorted(allow))
    return out


def main() -> int:
    cache = sys.argv[1] if len(sys.argv) > 1 else os.path.join(tempfile.gettempdir(), "blueprint-foreign")
    os.makedirs(cache, exist_ok=True)
    work = tempfile.mkdtemp(prefix="blueprint-foreign-")
    files = [fetch(cache, *t) for t in TRACES]
    events = 0
    tally = {"open": 0, "own": 0}
    for i, (path, (repo, _, rel, _)) in enumerate(zip(files, TRACES)):
        events += len(kev.read(path).events)
        o = bp("check", path, "-c", open_contract(path, os.path.join(work, f"{i}.open.yaml")))
        draft = os.path.join(work, f"{i}.yaml")
        own = bp("check", path, "-c", draft) if bp("init", path, "--all", "-o", draft, "--force") == 0 else 2
        tally["open"] += o == 0
        tally["own"] += own == 0
        print(f"{'PASS' if o == 0 else 'FAIL'}  {'PASS' if own == 0 else 'FAIL'}  {repo}/{rel}")
    other = [(a, b, bp("check", files[b], "-c", os.path.join(work, f"{a}.yaml"))) for a in RMW for b in RMW if a != b]
    for a, b, code in other:
        print(f"{'PASS' if code == 0 else 'FAIL'}  draft from rmw_qnx run {RMW.index(a) + 1}, checked on run {RMW.index(b) + 1}")
    n = len(TRACES)
    print(f"\n{n} traces, {events:,} events: open {tally['open']}/{n} pass, own draft {tally['own']}/{n} pass, "
          f"other run {sum(c == 0 for _, _, c in other)}/{len(other)} pass")
    return 0 if tally["open"] == n and tally["own"] == n else 1


if __name__ == "__main__":
    sys.exit(main())
