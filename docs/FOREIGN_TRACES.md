# Healthy traces from other projects

Every trace in `demo/` was recorded by us. To see how Blueprint behaves on
systems we know nothing about, we took healthy QNX 8.0 traces that other
public projects recorded and published as working runs: a baseline, a fixed
version or a healthy sample. The traces stay in their own repositories;
`tools/check_foreign_traces.py` fetches each one at a pinned commit, checks its
SHA-256 and runs Blueprint on it:

    python tools/check_foreign_traces.py

It takes about 50 seconds on an M2 Mac once the traces are downloaded (about
50 MB in all).

## What runs

- **open**: a contract that allows every message path the trace shows. Only
  the checks that need no design are left: wait cycles (deadlock), a reply far
  slower than every other on the same path, lost trace buffers, refusals by
  the kernel. A FAIL here would be a false alarm.
- **own**: `blueprint init --all` drafts a contract from the trace, and
  `check` runs the trace against its own draft.
- **other**: rmw_qnx published three runs of the same system, so the draft
  from each run is also checked against the other two.

## Results

39 traces from 11 projects, 1,979,736 events; 35 recorded on x86_64 and four on a
Raspberry Pi 5 (aarch64). The first eleven were added on 5 December 2026, the
other 28 on 7 December, found by searching public GitHub for `.kev` files their
authors publish as healthy runs:

| Project | Commit | Trace | open | own |
|---|---|---|---|---|
| [Aschenbath/kevscope](https://github.com/Aschenbath/kevscope) | `a64024e` | `tests/data/inherit.kev` | PASS | PASS |
| [Aschenbath/kevscope](https://github.com/Aschenbath/kevscope) | `a64024e` | `tests/data/ipc-inherit.kev` | PASS | PASS |
| [Aschenbath/kevscope](https://github.com/Aschenbath/kevscope) | `a64024e` | `tests/data/mutex-inherit.kev` | PASS | PASS |
| [chinesepowered/hack-qnx-latencylens](https://github.com/chinesepowered/hack-qnx-latencylens) | `d55afe5` | `demo/traces/fixed.kev` | PASS | PASS |
| [chinesepowered/hack-qnx-latencylens](https://github.com/chinesepowered/hack-qnx-latencylens) | `d55afe5` | `samples/traces/baseline.kev` | PASS | PASS |
| [chinesepowered/hack-qnx-latencylens](https://github.com/chinesepowered/hack-qnx-latencylens) | `d55afe5` | `samples/traces/inversion-fixed.kev` | PASS | PASS |
| [jajanb923-netizen/qnx-trace-lens](https://github.com/jajanb923-netizen/qnx-trace-lens) | `e3906f1` | `traces-real/trace-1cpu-pi.kev` | PASS | PASS |
| [Marc-Dvci/rmw_qnx](https://github.com/Marc-Dvci/rmw_qnx) | `ef78262` | `results/trace-ros2-20261107-053447/rmw_qnx.kev` | PASS | PASS |
| [Marc-Dvci/rmw_qnx](https://github.com/Marc-Dvci/rmw_qnx) | `ef78262` | `results/trace-ros2-20261107-063419/rmw_qnx.kev` | PASS | PASS |
| [Marc-Dvci/rmw_qnx](https://github.com/Marc-Dvci/rmw_qnx) | `ef78262` | `results/trace-ros2-20261107-080641/rmw_qnx.kev` | PASS | PASS |
| [mevlanayalcin/qtraceguard-qnx8](https://github.com/mevlanayalcin/qtraceguard-qnx8) | `1b54adb` | `samples/qnx8_live/qnx8_healthy.kev` | PASS | PASS |
| [NikhilGogu/qnx-trace-studio](https://github.com/NikhilGogu/qnx-trace-studio) | `febd1b8` | `tests/data/run1/prio_inherit.kev.gz` | PASS | PASS |
| [NikhilGogu/qnx-trace-studio](https://github.com/NikhilGogu/qnx-trace-studio) | `febd1b8` | `tests/data/run3/prio_inherit_rx.kev.gz` | PASS | PASS |
| [NikhilGogu/qnx-trace-studio](https://github.com/NikhilGogu/qnx-trace-studio) | `febd1b8` | `tests/data/run4/mutex_chain_hog.kev.gz` | PASS | PASS |
| [NikhilGogu/qnx-trace-studio](https://github.com/NikhilGogu/qnx-trace-studio) | `febd1b8` | `tests/data/run6/pool_inherit.kev.gz` | PASS | PASS |
| [NikhilGogu/qnx-trace-studio](https://github.com/NikhilGogu/qnx-trace-studio) | `febd1b8` | `tests/data/run1/ipc_fast.kev.gz` | PASS | PASS |
| [NikhilGogu/qnx-trace-studio](https://github.com/NikhilGogu/qnx-trace-studio) | `febd1b8` | `tests/data/run1/ipc_wide.kev.gz` | PASS | PASS |
| [NikhilGogu/qnx-trace-studio](https://github.com/NikhilGogu/qnx-trace-studio) | `febd1b8` | `tests/data/run3/rm_small.kev.gz` | PASS | PASS |
| [aldyferdiansyah3-lang/ipc-lens](https://github.com/aldyferdiansyah3-lang/ipc-lens) | `fdc92e8` | `traces/bench/healthy.kev` | PASS | PASS |
| [aldyferdiansyah3-lang/ipc-lens](https://github.com/aldyferdiansyah3-lang/ipc-lens) | `fdc92e8` | `traces/bench/inversion-inherit.kev` | PASS | PASS |
| [aldyferdiansyah3-lang/ipc-lens](https://github.com/aldyferdiansyah3-lang/ipc-lens) | `fdc92e8` | `traces/first.kev` | PASS | PASS |
| [alexisquirogaconsultor-droid/qnx-trace-copilot](https://github.com/alexisquirogaconsultor-droid/qnx-trace-copilot) | `2ba684d` | `testdata/real/runs/ipc_deadlock/after/after.kev` | PASS | PASS |
| [alexisquirogaconsultor-droid/qnx-trace-copilot](https://github.com/alexisquirogaconsultor-droid/qnx-trace-copilot) | `2ba684d` | `testdata/real/runs/ipc_prio_inversion/after/after.kev` | PASS | PASS |
| [alexisquirogaconsultor-droid/qnx-trace-copilot](https://github.com/alexisquirogaconsultor-droid/qnx-trace-copilot) | `2ba684d` | `testdata/real/runs/missed_deadline/after/after.kev` | PASS | PASS |
| [alexisquirogaconsultor-droid/qnx-trace-copilot](https://github.com/alexisquirogaconsultor-droid/qnx-trace-copilot) | `2ba684d` | `testdata/real/runs/priority_inversion/after/after.kev` | PASS | PASS |
| [alexisquirogaconsultor-droid/qnx-trace-copilot](https://github.com/alexisquirogaconsultor-droid/qnx-trace-copilot) | `2ba684d` | `testdata/real/runs/pulse_drop/after/after.kev` | PASS | PASS |
| [alexisquirogaconsultor-droid/qnx-trace-copilot](https://github.com/alexisquirogaconsultor-droid/qnx-trace-copilot) | `2ba684d` | `testdata/real/runs/slow_resmgr/after/after.kev` | PASS | PASS |
| [ml13c/resiliencelab](https://github.com/ml13c/resiliencelab) | `3cf3eac` | `traces/2026-11-10-killcheck/probe.kev` | PASS | PASS |
| [ml13c/resiliencelab](https://github.com/ml13c/resiliencelab) | `3cf3eac` | `traces/2026-11-14-demo-precise/baseline.kev.gz` | PASS | PASS |
| [ml13c/resiliencelab](https://github.com/ml13c/resiliencelab) | `3cf3eac` | `traces/2026-11-14-demo-precise/fixed.kev.gz` | PASS | PASS |
| [ml13c/resiliencelab](https://github.com/ml13c/resiliencelab) | `3cf3eac` | `traces/2026-11-14-demo-precise/fixed_direct.kev.gz` | PASS | PASS |
| [Adedayoke/kevlint](https://github.com/Adedayoke/kevlint) | `edefe1a` | `fixtures/demo_normal.kev` | PASS | PASS |
| [Adedayoke/kevlint](https://github.com/Adedayoke/kevlint) | `edefe1a` | `fixtures/demo_fixed.kev` | PASS | PASS |
| [Adedayoke/kevlint](https://github.com/Adedayoke/kevlint) | `edefe1a` | `fixtures/demo_markers_fixed.kev` | PASS | PASS |
| [Adedayoke/kevlint](https://github.com/Adedayoke/kevlint) | `edefe1a` | `fixtures/system_idle.kev` | PASS | PASS |
| [Adedayoke/kevlint](https://github.com/Adedayoke/kevlint) | `edefe1a` | `fixtures/system_busy.kev` | PASS | PASS |
| [Marc-Dvci/rmw_qnx](https://github.com/Marc-Dvci/rmw_qnx) | `ef78262` | `results/trace-20261107-003244/msg.kev` | PASS | PASS |
| [hashry-tech/msgscope](https://github.com/hashry-tech/msgscope) | `9250c92` | `tests/fixtures/t9a.kev` | PASS | PASS |
| [hashry-tech/msgscope](https://github.com/hashry-tech/msgscope) | `9250c92` | `tests/fixtures/t9d.kev` | PASS | PASS |

Full commits and SHA-256 are in the script. Three of the qnx-trace-studio files
(`ipc_fast`, `ipc_wide`, `rm_small`) are workloads their author does not label
healthy or faulty; Blueprint finds nothing wrong in them.

**other**: 4 of 6 pass. The two that fail are drafts from runs 1 and 2
checked on run 3, which shows two messages from `pipe` to the process manager
that the first two runs do not. Blueprint is right that run 3 did something the
draft never saw; whether that path belongs in the design is the team's call.
That is what a draft is for: it lists what one run did, and someone who knows
the system decides what to keep.

## What it found in Blueprint

The first run of `own` failed five of the eleven. In all five, messages went
between processes with the same name, usually two copies of one program, and
`init` left that path out of the draft while `check` flagged it. The draft now lists it, marked
"same program" (commit
[deb310e](https://github.com/DmitriyTopka/qnx-blueprint/commit/deb310e)),
and all eleven pass.

The 28 added on 7 December found two more, both fixed in commit
[bd7fcbf](https://github.com/DmitriyTopka/qnx-blueprint/commit/bd7fcbf):

- `init` left the replies on a "same program" path out of that server's reply
  budget, so `check` failed two drafts on the traces they came from. They now
  count.
- A shell waiting for its child (`waitpid()`, which reaches the process manager
  as `_PROC_WAIT`) sat REPLY-blocked on `procnto` to the end of one Pi 5 trace,
  and Blueprint called it a stuck reply. It is now left alone.

Before the fixes, 27 of the 28 passed `open` and 25 passed `own`.

## Left out

Eight more traces could not be used. From the first set: two from
`adityareddy-dev/qnx-deadline-debugger` were recorded with filters that keep
no message events, so `init` has nothing to draft, and four from
`vychopade/qbridge` could not be downloaded on 5 December 2026 (the
repository answers 404). From the second set, two had no message events:
`4_Trace_Files/icu_prioritizer.kev` from
`sedhuraman7/QNX_India_Hackathon_CHN_2026_Team_02` and `tests/fixtures/t3a.kev`
from `hashry-tech/msgscope`.

The parser was not compared with `traceprinter` on these files; for that,
see [TRACEPRINTER.md](TRACEPRINTER.md).
