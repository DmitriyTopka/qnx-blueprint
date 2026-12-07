"""Run Blueprint on healthy QNX traces that other public projects recorded.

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
    # added 07.12.2026: 28 more healthy traces, found by searching public GitHub
    ("NikhilGogu/qnx-trace-studio", "febd1b862b0a01e0386163e67873d083747599c6", "tests/data/run1/prio_inherit.kev.gz", "786d10f89758cb311c61f7c8efbabbfdb13c9faa4676a82845670e3577836841"),
    ("NikhilGogu/qnx-trace-studio", "febd1b862b0a01e0386163e67873d083747599c6", "tests/data/run3/prio_inherit_rx.kev.gz", "0b7344a1e0ec26c0580e2fa46423f52c9c0b62a491e29860002d54958d0c1d0e"),
    ("NikhilGogu/qnx-trace-studio", "febd1b862b0a01e0386163e67873d083747599c6", "tests/data/run4/mutex_chain_hog.kev.gz", "f413aa319f02f1f9f97e4e7442727c1ca82fea83827316880ab6b1c8aa787907"),
    ("NikhilGogu/qnx-trace-studio", "febd1b862b0a01e0386163e67873d083747599c6", "tests/data/run6/pool_inherit.kev.gz", "0a9f300f5eb290281e0443c819c810570f1bfcb51d26e2a28163bac49ea37507"),
    ("NikhilGogu/qnx-trace-studio", "febd1b862b0a01e0386163e67873d083747599c6", "tests/data/run1/ipc_fast.kev.gz", "cccb459fe9cd28b22ee284a30eafd6b2ec5a07e2bd8b428cc0d812176fbe8ced"),
    ("NikhilGogu/qnx-trace-studio", "febd1b862b0a01e0386163e67873d083747599c6", "tests/data/run1/ipc_wide.kev.gz", "1d9f92279b7672abb4f6daddcc54989b7e594897bf4a60bdd3aff73c78328128"),
    ("NikhilGogu/qnx-trace-studio", "febd1b862b0a01e0386163e67873d083747599c6", "tests/data/run3/rm_small.kev.gz", "081bcddcc292a4de7615416de476b81149879c75b3a4d030f52c1e860f288207"),
    ("aldyferdiansyah3-lang/ipc-lens", "fdc92e8c74d68f4c0fea9bdc692e78bd0905646f", "traces/bench/healthy.kev", "fc1ead5598724f55165a6e0d425b4f17ff8f67ea65980a9b44c56330220f096c"),
    ("aldyferdiansyah3-lang/ipc-lens", "fdc92e8c74d68f4c0fea9bdc692e78bd0905646f", "traces/bench/inversion-inherit.kev", "1052d5acc8d90b541d07e3fffed3512d95b2760a88e538fff06f49b8b7a192ee"),
    ("aldyferdiansyah3-lang/ipc-lens", "fdc92e8c74d68f4c0fea9bdc692e78bd0905646f", "traces/first.kev", "a3fd9d4f8f3c9fc42cbac17eb731f4d849f1477fa2b55f3b557d0bba3bdd4c58"),
    ("alexisquirogaconsultor-droid/qnx-trace-copilot", "2ba684dd24dc5b25626321284b87e33010db6d32", "testdata/real/runs/ipc_deadlock/after/after.kev", "b7f878630fce641c89e06e8eeedccff463e7cad2efefd51eab163d62695ed09d"),
    ("alexisquirogaconsultor-droid/qnx-trace-copilot", "2ba684dd24dc5b25626321284b87e33010db6d32", "testdata/real/runs/ipc_prio_inversion/after/after.kev", "33e97b6d6fd855a6116da42156e6e4e8ad07538b3c68b57b1de7c644f88ab9de"),
    ("alexisquirogaconsultor-droid/qnx-trace-copilot", "2ba684dd24dc5b25626321284b87e33010db6d32", "testdata/real/runs/missed_deadline/after/after.kev", "1e085801ef71366926496f012a8c7c694fbf31a0915e07de64ed91ae86724736"),
    ("alexisquirogaconsultor-droid/qnx-trace-copilot", "2ba684dd24dc5b25626321284b87e33010db6d32", "testdata/real/runs/priority_inversion/after/after.kev", "ef4b65fe9cd77398a9c46b87cf72ee5f9a807186de37f765045d00354d6e1c79"),
    ("alexisquirogaconsultor-droid/qnx-trace-copilot", "2ba684dd24dc5b25626321284b87e33010db6d32", "testdata/real/runs/pulse_drop/after/after.kev", "06e081fd8f03241659c28f896fbb2e0d890f1f4cef73acb1b088cc5dbaf43f97"),
    ("alexisquirogaconsultor-droid/qnx-trace-copilot", "2ba684dd24dc5b25626321284b87e33010db6d32", "testdata/real/runs/slow_resmgr/after/after.kev", "d7e4edfc832cdb8f3bb688f93f80e75750c3c15aa0573fbcc114ee043939299d"),
    ("ml13c/resiliencelab", "3cf3eac24decf3e09655b29c4c0de47fadbd4fc2", "traces/2026-11-10-killcheck/probe.kev", "5c4ccdda599471513bcd5f18496969b697e12d79bdf3e878714f86dbf245ebd0"),
    ("ml13c/resiliencelab", "3cf3eac24decf3e09655b29c4c0de47fadbd4fc2", "traces/2026-11-14-demo-precise/baseline.kev.gz", "4ea6e6d69cebdad0d1b0367e195f26e5225d075deec8adfca5838a7cc028b0c1"),
    ("ml13c/resiliencelab", "3cf3eac24decf3e09655b29c4c0de47fadbd4fc2", "traces/2026-11-14-demo-precise/fixed.kev.gz", "d4349fe6d4eeefb98322001fa9b0c5337601f13e46549ed3360920cae6059096"),
    ("ml13c/resiliencelab", "3cf3eac24decf3e09655b29c4c0de47fadbd4fc2", "traces/2026-11-14-demo-precise/fixed_direct.kev.gz", "e2c197612553df46e8413d8cf66a1e3457fcc813c8cc12d24891edbba30b5fd5"),
    ("Adedayoke/kevlint", "edefe1a5383ddc743132c99b929db11ffdbc4ffd", "fixtures/demo_normal.kev", "b30534b8d9fb5b192da6a158878a65e79689e58527a173990f13b3f45bdfaf4f"),
    ("Adedayoke/kevlint", "edefe1a5383ddc743132c99b929db11ffdbc4ffd", "fixtures/demo_fixed.kev", "44f57b380e3de22a5b5c6bdecb92d42c39191024432c9e83f23f8ab05b2e7e8e"),
    ("Adedayoke/kevlint", "edefe1a5383ddc743132c99b929db11ffdbc4ffd", "fixtures/demo_markers_fixed.kev", "1f901a84c7ff92bed4f4d02b883d64c7fa0e8e8388925fd9ea2c2b0862604130"),
    ("Adedayoke/kevlint", "edefe1a5383ddc743132c99b929db11ffdbc4ffd", "fixtures/system_idle.kev", "906c11f6d7b5513268effe8bd98895e70666d3bc2da820de10210b13e6cd342d"),
    ("Adedayoke/kevlint", "edefe1a5383ddc743132c99b929db11ffdbc4ffd", "fixtures/system_busy.kev", "8b18ddceaca4cdc506f6b05aa602912859e19c84b6632e77e03fc93013bfb262"),
    ("Marc-Dvci/rmw_qnx", "ef782629137fc2d2c0ab6d734c8e96555c03747d", "results/trace-20261107-003244/msg.kev", "4f0a243c88cd8d751a39a3afab8a807c262c3c4f82e94d88bee7a2af45e2c855"),
    ("hashry-tech/msgscope", "9250c923fe5994cbfa2267249377e4e12dc1cd44", "tests/fixtures/t9a.kev", "83782c18412f98f50b1d8d867ebbdf8f3fd3f0d1e97c69796f8fc908c3849a55"),
    ("hashry-tech/msgscope", "9250c923fe5994cbfa2267249377e4e12dc1cd44", "tests/fixtures/t9d.kev", "2f36048cf9d9d9f8ec1aa6f699db0743d607b968d91a914f7b2ad4c467926c4f"),
]
RMW = [7, 8, 9]   # three runs of the same system, by index in TRACES


def fetch(cache, repo, commit, path, sha):
    local = os.path.join(cache, sha[:16] + (".kev.gz" if path.endswith(".gz") else ".kev"))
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
