# Blueprint's parser against QNX traceprinter

Every trace in this repository was printed with `traceprinter -f` from QNX SDP 8.0 on the target and compared with what Blueprint parses (`python -m blueprint.tpcompare run.kev run.tp`). Each event is matched on time, CPU and class; kernel calls also on the call number and entry or exit, thread states on pid, tid and priority, message sends on rcvid and server pid. Compared on 04.11.2026.

| Trace | Architecture | Events | Details compared | Result |
|---|---|---|---|---|
| `demo/cockpit/traces/backdoor.kev` | x86_64 | 42894 | 35534 | MATCH |
| `demo/cockpit/traces/camera-dies-fixed.kev` | x86_64 | 47626 | 39534 | MATCH |
| `demo/cockpit/traces/camera-dies.kev` | x86_64 | 44054 | 36371 | MATCH |
| `demo/cockpit/traces/camera-hang-fixed.kev` | x86_64 | 41230 | 34363 | MATCH |
| `demo/cockpit/traces/camera-hang-late.kev` | x86_64 | 7972 | 6500 | MATCH |
| `demo/cockpit/traces/camera-hang.kev` | x86_64 | 34857 | 29227 | MATCH |
| `demo/cockpit/traces/deadlock-late.kev` | x86_64 | 7031 | 5717 | MATCH |
| `demo/cockpit/traces/deadlock.kev` | x86_64 | 33405 | 28125 | MATCH |
| `demo/cockpit/traces/ok-late.kev` | x86_64 | 15216 | 12347 | MATCH |
| `demo/cockpit/traces/ok.kev` | x86_64 | 40503 | 33530 | MATCH |
| `demo/cockpit/traces/prio-inversion-fixed.kev` | x86_64 | 49763 | 42279 | MATCH |
| `demo/cockpit/traces/prio-inversion.kev` | x86_64 | 51196 | 43411 | MATCH |
| `demo/cockpit/traces/resmgr-backdoor.kev` | x86_64 | 38677 | 31839 | MATCH |
| `demo/cockpit/traces/resmgr-ok.kev` | x86_64 | 44018 | 36799 | MATCH |
| `demo/cockpit/traces/slow-reply.kev` | x86_64 | 35517 | 29769 | MATCH |
| `tests/data/aarch64/deadlock.kev` | aarch64 | 38329 | 32503 | MATCH |
| `tests/data/aarch64/ok.kev` | aarch64 | 49581 | 41687 | MATCH |
| `tests/data/aarch64/prio-inversion.kev` | aarch64 | 56930 | 48963 | MATCH |
| `tests/data/aarch64/resmgr-backdoor.kev` | aarch64 | 47848 | 40264 | MATCH |
| `tests/data/cockpit_fast_ok.kev` | x86_64, no -w | 58118 | 47925 | MATCH |
| `demo/stock/stock.kev` | x86_64, QNX services only | 59159 | 48192 | MATCH |
| `tests/data/secure/x86_64/ok.kev.gz` | x86_64, `--secpol=secure` | 50400 | 42189 | MATCH |
| `tests/data/secure/x86_64/backdoor.kev.gz` | x86_64, `--secpol=secure` | 56524 | 47319 | MATCH |
| `tests/data/secure/x86_64/resmgr-backdoor.kev.gz` | x86_64, `--secpol=secure` | 53514 | 44671 | MATCH |
| `tests/data/secure/aarch64/backdoor.kev.gz` | aarch64, `--secpol=secure` | 67147 | 56795 | MATCH |

In all, 1,071,509 events in 25 traces, 895,853 of them compared in detail: no event missing, none extra, no detail different.

All 25 printouts are kept compressed in `tests/data/traceprinter/` (10 MB), so the whole table can be repeated without a QNX target or SDP:

```
python tools/check_traceprinter.py
```

It prints one line per trace and the totals above, in about 9 seconds on an M2 Mac. The four secure-mode printouts were made again on 02.12.2026 from the same `.kev` files with the SDP 8.0 `traceprinter` on the host, since the ones printed on the target were not kept. Three of the printouts are also compared by `tests/test_traceprinter.py` on every push.

## Traces from other projects, on real boards

On 1 December 2026 we ran the same comparison on nine traces that two other open-source projects publish in their own repositories, recorded on Raspberry Pi boards (the board is named in each trace header). The files are not copied here; each link points at the commit we read, and the SHA-256 of every file matched the one its source lists. They were printed with the SDP 8.0 host `traceprinter`.

| Trace | Board | Events | Details compared | Result |
|---|---|---|---|---|
| [aumerrr/qnx_med](https://github.com/aumerrr/qnx_med/blob/7afc4a0/qnx_med_multicore_processing/qnx_med_multicore_processing/results/trace.kev) | Raspberry Pi 4B | 2504353 | 2167184 | MATCH |
| [ml13c/resiliencelab](https://github.com/ml13c/resiliencelab/blob/3cf3eac/traces/2026-11-14-demo-precise/baseline.kev.gz) | Raspberry Pi 5 | 229806 | 184674 | MATCH |
| [ml13c/resiliencelab](https://github.com/ml13c/resiliencelab/blob/3cf3eac/traces/2026-11-14-demo-precise/control_fifo.kev.gz) | Raspberry Pi 5 | 211958 | 175409 | MATCH |
| [ml13c/resiliencelab](https://github.com/ml13c/resiliencelab/blob/3cf3eac/traces/2026-11-14-demo-precise/control_rr.kev.gz) | Raspberry Pi 5 | 203383 | 169647 | MATCH |
| [ml13c/resiliencelab](https://github.com/ml13c/resiliencelab/blob/3cf3eac/traces/2026-11-14-demo-precise/defect.kev.gz) | Raspberry Pi 5 | 218185 | 182439 | MATCH |
| [ml13c/resiliencelab](https://github.com/ml13c/resiliencelab/blob/3cf3eac/traces/2026-11-14-demo-precise/defect_cpu0.kev.gz) | Raspberry Pi 5 | 212826 | 174650 | MATCH |
| [ml13c/resiliencelab](https://github.com/ml13c/resiliencelab/blob/3cf3eac/traces/2026-11-14-demo-precise/fixed.kev.gz) | Raspberry Pi 5 | 213272 | 178905 | MATCH |
| [ml13c/resiliencelab](https://github.com/ml13c/resiliencelab/blob/3cf3eac/traces/2026-11-14-demo-precise/fixed_direct.kev.gz) | Raspberry Pi 5 | 200884 | 166660 | MATCH |
| [ml13c/resiliencelab](https://github.com/ml13c/resiliencelab/blob/3cf3eac/traces/2026-11-10-killcheck/probe.kev) | Raspberry Pi 5 | 193339 | 155869 | MATCH |

In all, 4,188,006 events in nine traces, 3,555,437 of them compared in detail: no event missing, none extra, no detail different. These traces were the first with user events in them, and they showed that `tpcompare` did not know traceprinter's `USREVENT` class name: 800 user events per trace (80 in `probe.kev`) were counted as extra until the name was added. The parser itself needed no change.
