# Questions people ask about Blueprint

## What does Blueprint check that a trace alone cannot tell you?

A trace records what happened. Blueprint starts from a written design of what
should happen, the contract, and reports every place where the two differ.
It gives an exit code, so a regression fails a build without anyone opening
a timeline. When you do want the timeline, `--perfetto` writes one with every
message drawn as an arrow.

## Do I need hardware, the SDP or a license to try it?

No. `blueprint demo` replays fifteen traces recorded on QNX 8.0 in QEMU and
runs on any machine with Python 3.10 or newer. Recording your own traces
needs a QNX 8.0 target. A QEMU image from `mkqnximage` is enough, and the free
QNX Everywhere license covers that.

## Which targets has it been run on?

QNX 8.0.0 in QEMU with software emulation (TCG) on an Apple M2 Pro host, on
two architectures: x86_64, and aarch64le on the QEMU virt board (cortex-a57).
We rebuilt the demo for aarch64 with `qcc -Vgcc_ntoaarch64le`, recorded the
same eleven scenarios there, and every one gave the same result as on x86_64
without a change to Blueprint. Four of those traces are test fixtures in
`tests/data/aarch64`. We have not run it on a board.

## What does tracing cost the system?

We have not measured the overhead on hardware. On our QEMU target a
four-second wide trace of the demo is about 1.3 MB. Record with
`tracelogger -w`: without it the edges and blocking still come through, but
thread priorities and message contents do not, and Blueprint says so
(`trace-mode`) instead of quietly skipping the checks that need them.

## How does it avoid false alarms?

- A server is called stuck only if it has held a client longer than its
  reply budget and five times the slowest reply seen on that edge, so a trace
  that ends mid-reply does not count.
- The priority inversion check does not use the rule "server priority below
  client priority". QNX hands the client's priority to the server, so that
  rule would fire on every healthy system. It looks at what the kernel
  scheduled instead, and it is off unless the contract asks for it.
- A trace that lost kernel buffers fails as `trace-loss` and is not checked as
  if it were complete.
- A trace with no answered message fails as `no-traffic`, so an empty or
  stalled recording cannot pass.
- The recorded scenarios are checked against results written down before the
  checks ran, in `demo/cockpit/scenarios.yaml`, and CI replays them.

## Is Claude required? What does it see?

No. The checks are plain code and decide pass or fail on their own. With
`--explain`, Claude gets one finding at a time: the trace events behind it,
the contract and the source files you name with `--source`. Nothing else
from the trace leaves your machine. Any event id in the answer that
Blueprint did not send is removed, and an answer left without evidence is
marked unverified. One explanation averages about 10,500 input and 1,000
output tokens, about 0.06 USD with claude-opus-5-5. Answers are cached next
to the contract, so CI and the demo run offline.

## How do you know the parser reads the trace correctly?

We printed every trace in the repository with `traceprinter` from QNX SDP 8.0
on the target and compared it with Blueprint's reading, event by event, on
time, CPU, class, kernel call number, thread pid, tid and priority, and
message rcvid and server pid. 1,071,509 events across 25 traces on x86_64 and
aarch64, with and without wide mode and in secure mode: no event missing, none extra, no detail
different. See `docs/TRACEPRINTER.md`; three printouts run as a test on every
push.

## How fast is it?

Checking a 51,196-event trace takes about 0.35 s on an Apple M2 Pro. The
parser is pure Python and reads the `.kev` file directly.

## Does it cover resource managers?

Yes. `open()`, `read()` and `devctl()` reach a resource manager as messages,
so Blueprint checks those edges like any `MsgSend`. The demo runs gps as a
resource manager at `/dev/cockpit/gps`, and the evidence names the
resource manager messages (`_IO_CONNECT`, `_IO_READ`, ...).

## What about mutexes and condition variables?

Not covered. The contract is about which processes talk to which, and a
mutex wait stays inside one process. A deadlock on mutexes does not show up
as a `wait-cycle` finding.

## Can the kernel enforce the contract?

Yes. `blueprint secpol` writes the channel rules of a QNX security policy
from the contract, and `--check` compares any policy with the contract. On
QNX 8.0 images for x86_64 and aarch64 booted in `--secpol=secure` mode, with
a policy that matches the contract, ssh and tracing work, the healthy cockpit passes, and
both backdoors (through `name_open()` and through `open()` on the resource
manager) fail in the kernel with "Operation not permitted". The details are
in `demo/cockpit/secpol/README.md`.

## How do I write a contract for a system that already exists?

Record a trace and run `blueprint init run.kev -o blueprint.yaml`. It writes a
draft with the application processes, every edge the trace showed and its
message count, and reply budgets at four times the slowest reply seen. Delete
the edges you did not design. That decision is the useful part, and it stays
with you: a draft taken from a trace with a backdoor contains the backdoor.

## How do I use it in CI?

Commit a trace, or record one in a job that boots your QEMU image, and add
the action from this repository. It writes an HTML report, JSON and a
Perfetto trace, puts a summary on the job page and fails the job on any
error. See the README.

## Is the timing trustworthy?

Times come from the trace clock. Under emulation they are inflated and
uneven: one re-recording of the healthy demo went over a 20 ms budget once
(25 ms). Set budgets generously under QEMU and measure real latencies on
hardware.

## What is in the repository and what is not?

Our own code, the demo system, traces and policies recorded from it,
and the cached explanations. No SDP files, headers, images or QNX
documentation. Apache-2.0. QNX is a trademark of BlackBerry Limited; this
project is not affiliated with or endorsed by BlackBerry.
