# The demo scenarios, recorded 20 times each

The 15 traces in `demo/cockpit/traces` are one recording per scenario. To see
whether the verdicts hold on a fresh recording and not just on the one we
kept, we booted the same QNX 8.0 x86_64 image in QEMU (2 vCPUs) on
December 9, 2026 and recorded every scenario 20 times with
`demo/cockpit/cockpit-run.sh`: 300 runs, 10,678,882 events. The cockpit
binary was rebuilt from `demo/cockpit/cockpit.c` with `qcc` first and came out
byte for byte the same as the one in the image.

Each run was checked the way `blueprint demo` checks a scenario, against
`demo/cockpit/blueprint.yaml` and the expectations in
`demo/cockpit/scenarios.yaml`: the verdict and the set of failing checks must
both match.

```
python tools/check_repeats.py raw/
```

| scenario | expected | as expected | checks that failed |
|---|---|---|---|
| deadlock | fail | 20/20 | unexpected-edge, wait-cycle |
| backdoor | fail | 20/20 | unexpected-edge |
| camera-hang | fail | 20/20 | isolation |
| camera-dies | fail | 20/20 | isolation |
| slow-reply | fail | 20/20 | reply-budget |
| deadlock-late | fail | 20/20 | wait-cycle |
| camera-hang-late | fail | 20/20 | isolation |
| prio-inversion | fail | 20/20 | priority-inversion, reply-budget |
| resmgr-backdoor | fail | 20/20 | unexpected-edge |
| ok | pass | 19/20 | reply-budget once |
| ok-late | pass | 20/20 | none |
| camera-hang-fixed | pass | 20/20 | none |
| camera-dies-fixed | pass | 19/20 | reply-budget once |
| prio-inversion-fixed | pass | 19/20 | reply-budget once |
| resmgr-ok | pass | 18/20 | reply-budget twice |

Every broken build was caught in all 20 runs, each time by exactly the checks
it was built to show: 180 of 180. The structural checks (unexpected-edge,
wait-cycle, isolation, priority-inversion) gave the same answer on all 300
runs and raised nothing on a healthy build.

## What did not hold

**Five healthy runs went over a reply budget** (115 of 120 healthy runs
passed). In each one, a single reply out of 42 to 51 took 23 to 64 ms against
a 20 ms budget, or 139 ms against nav's 50 ms, while every other reply on the
same path in the same run stayed inside the budget. The report shows where the
time went: in each of the five runs a server is shown as running for 12 to
40 ms on one message, on a path where the other replies come back in time.
We read that as time the emulator lost rather than time our code spent. These
recordings ran on an x86_64 guest emulated in software on an Apple M2, so the
guest clock keeps going while its virtual CPU waits for the host. The
[FAQ](FAQ.md) already says to set budgets generously under QEMU; we did not
raise the budgets to make these runs pass. On hardware the same check is
what you want to fail.

**One run found a bug in Blueprint, now fixed.** In round 5 of
`prio-inversion`, display sent one more message to logger after the trace
had stopped and before `pidin` ran. The snapshot showed display REPLY-blocked,
the trace did not have that send, and the stuck-reply check took the wait to
have lasted the whole trace, which raised a third finding. A thread that sends
and gets replies in the trace was not blocked all along, so the check now
counts its wait from its last message in the trace
([`blueprint/checks.py`](../blueprint/checks.py), `_last_seen`), and a test
pins it (`tests/test_checks.py`, `SnapshotAfterTrace`). With the fix the run
is as expected. The 15 shipped reports did not change by a byte, and the 39
foreign traces give the same results.

## The traces

All 300 runs (`.kev`, `.pidin` and the program output), 118 MB:
[repeats-0912.tar.gz](https://github.com/DmitriyTopka/qnx-blueprint/releases/download/v0.3.5/repeats-0912.tar.gz),
SHA-256 `c10c1a6bd038776c329a397742a033c82c13a9e67c0522062063da6986dbe906`.
The verdict of every run is in [repeats_0912.json](repeats_0912.json).

```
curl -LO https://github.com/DmitriyTopka/qnx-blueprint/releases/download/v0.3.5/repeats-0912.tar.gz
tar -xzf repeats-0912.tar.gz
python tools/check_repeats.py raw/
```
