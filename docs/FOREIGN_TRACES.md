# Healthy traces from other projects

Every trace in `demo/` was recorded by us. To see how Blueprint behaves on
systems we know nothing about, we took healthy QNX 8.0 traces that other
public projects recorded and published as working runs: a baseline, a fixed
version or a healthy sample. The traces stay in their own repositories;
`tools/check_foreign_traces.py` fetches each one at a pinned commit, checks its
SHA-256 and runs Blueprint on it:

    python tools/check_foreign_traces.py

It takes about a minute and a half on an M2 Mac, most of it downloading.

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

Eleven traces from five projects, 602,275 events, all x86_64:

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

Full commits and SHA-256 are in the script.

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

## Left out

Six more traces in the same set could not be used: two from
`adityareddy-dev/qnx-deadline-debugger` were recorded with filters that keep
no message events, so `init` has nothing to draft, and four from
`vychopade/qbridge` could not be downloaded on 5 December 2026 (the
repository answers 404).

The parser was not compared with `traceprinter` on these files; for that,
see [TRACEPRINTER.md](TRACEPRINTER.md).
