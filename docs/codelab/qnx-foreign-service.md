id: qnx-foreign-service
title: Hold a QNX service you did not write to its design
summary: Take BlackBerry's open-source QNX POSIX Publish Subscribe as it ships, draft its contract from one healthy kernel trace, turn the contract into the rules of a security policy, and run the service on QNX 8.0 in fully secure mode while the kernel turns away the shell the contract never lists.
categories: Security
tags: intermediate
difficulty: 3
status: published
authors: Dmytro Topka
feedback_link: https://github.com/DmitriyTopka/qnx-blueprint/issues


# Hold a QNX service you did not write to its design

## Welcome
Duration: 2:00

The two other codelabs use a demo system that was written for them. Real
projects are made of code somebody else wrote. This one takes
[QNX POSIX Publish Subscribe](https://github.com/qnx/qnx-posix-publish-subscribe)
(QPP, by BlackBerry, Apache-2.0), a resource manager that serves vehicle
signals as files under `/dev/signal`, and holds it to a design without
changing a line of it. In this codelab you will:

1. draft QPP's contract from a healthy kernel trace and read what it says;
2. turn the contract into the rules of a QNX security policy;
3. learn the rest of the policy on a develop image, and see what learning
   gets wrong;
4. join the two, check the result against the contract, and compile it;
5. boot QNX 8.0 in fully secure mode and prove the kernel runs that file;
6. run QPP under it, and find who the kernel turned away in a kernel trace.

The outputs here come from our run on 5 December 2026: QNX SDP 8.0, QEMU
virt aarch64 on an M2 Mac, QPP built unchanged. Every file of that run,
the trace included, is in
[demo/external/qpp/secpol](https://github.com/DmitriyTopka/qnx-blueprint/tree/main/demo/external/qpp/secpol).
Steps 1, 2, 4 and the trace check in step 7 run on any host with Python, no
SDP, and give the same files byte for byte; we reran them on 7 December. The
target steps have been run once, by the author, and not yet by a second
reader. Some numbers change from run to run: message counts, the length of
the learned policy, its md5, the number of refusals.

Positive
: New to `secpolgenerate` and secure images? The companion codelab
[Lock a QNX 8.0 system to its design](https://dmitriytopka.github.io/qnx-blueprint/codelab/secure-image/)
walks through the same cycle on a small system, with every command
explained. This one assumes you have done it or are happy to look things up
there.

---

## Prerequisites
Duration: 5:00

- Python 3.10+ and Blueprint 0.3.3 or later: `pip install qnx-blueprint`.
  Steps 1 and 2 need nothing else.
- For the target steps: QNX SDP 8.0 with `source qnxsdp-env.sh` done, so
  that `make`, `mkqnximage` and `secpolcompile` are on the path, and
  `qemu-system-aarch64`. On Apple Silicon the SDP host tools run in an x86_64
  Linux VM or container that sees your lab folder at the same path, as the
  companion codelab describes under "On Apple Silicon".
- An ssh key pair, here `$HOME/.ssh/id_ed25519.pub`.
- The Blueprint repository, for the recorded trace and the helper scripts:

```console
git clone https://github.com/DmitriyTopka/qnx-blueprint
cd qnx-blueprint
export S=demo/external/qpp/secpol LAB=$HOME/qpp-lab
mkdir -p $LAB
```

Only aarch64 was run in secure mode. The x86_64 QPP image in
`demo/external/qpp` was built without a policy, and on x86_64 the cockpit's
secure image needed extra `sshd_t` rules, so expect a few more there.

---

## Draft the contract from one healthy run
Duration: 5:00

`demo/external/qpp/traces/healthy.kev.gz` is a 6 s kernel trace of QPP at
work on QNX 8.0: the `qpp` server, the `echo-actuator` connector, the sample
publisher and consumer. It was recorded with `tracelogger -w` and nothing
else; to record your own, the first codelab shows how. Ask Blueprint for a
first draft:

```console
blueprint init demo/external/qpp/traces/healthy.kev.gz --system qpp -o $LAB/blueprint.yaml
```

```
left out (system services or no messages with the others): devb-eide, io-sock, io-usb-otg, mkdir, pid1708057, ..., pipe, procnto-smp-instr, sh, sleep, slogger2, tracelogger
```

```yaml
system: qpp
processes: [echo-actuator, qpp, sample-signal-consumer, sample-signal-publisher]
allow:
  - echo-actuator -> qpp          # 14 messages
  - sample-signal-consumer -> qpp  # 29 messages
  - sample-signal-publisher -> qpp  # 26 messages, 1 errors
reply_budget_ms:
  qpp: 50                         # reply times left out: QNX software timings are not published
  default: 50
```

On your screen the comment after `qpp: 50` shows the slowest and the median
reply `init` saw. We leave those numbers out here: QNX software timings are
not published.

Read it as a design review. Three message paths, all into `qpp`; nobody
calls anybody else. `sh` is on the "left out" line: the shell that started
everything is not part of the system, so the contract does not let it talk
to `qpp`. That one line decides what happens to the shell in step 7.

Negative
: A draft lists what one run did, not what the design allows. Delete any
edge you did not design before you go on. Here all three are QPP's own.

---

## Turn the contract into policy rules
Duration: 3:00

```console
blueprint secpol -c $LAB/blueprint.yaml --attach qpp=/dev/signal -o $LAB/qpp-contract.secpol
grep -v '^#' $LAB/qpp-contract.secpol
```

```
type echo_actuator_t;
type qpp_t;
type sample_signal_consumer_t;
type sample_signal_publisher_t;

allow_attach qpp_t /dev/signal;

allow echo_actuator_t qpp_t:channel connect;
allow sample_signal_consumer_t qpp_t:channel connect;
allow sample_signal_publisher_t qpp_t:channel connect;
```

One type per process, one `channel connect` rule per edge, and the one path
`qpp` serves. The file is byte for byte `$S/qpp-contract.secpol`
(`cmp` says nothing). It covers only the four processes. Everything else a
QNX system needs, ssh, logging, the shell, the process manager, comes from
learning in the next step.

---

## Learn the rest on a develop image
Duration: 15:00

Build QPP unchanged for QNX 8.0 from its own repository:

```console
git clone https://github.com/qnx/qnx-posix-publish-subscribe $LAB/qpp
cd $LAB/qpp && make && cd -
```

The image needs the four binaries, two config files, and a start script that
starts each process with its type from the contract. `$S/qpp-secpol-start.sh`
is that script: `on -T qpp_t qpp ...`, `on -T echo_actuator_t echo-actuator
...`, and so on. Its last line writes to `/dev/signal` from the shell, as
QPP's own README does with `echo 28 > /dev/signal/...`. Keep it.

```console
mkdir -p $LAB/dev/local/snippets && cd $LAB/dev
Q=$LAB/qpp; F=$Q/signal-framework
cat > local/snippets/system_files.custom <<EOF
[perms=755] bin/traceprinter=usr/bin/traceprinter
[perms=755] bin/qpp=$Q/qpp/nto/aarch64/o.le/qpp
[perms=755] bin/echo-actuator=$F/connectors/echo-actuator/nto/aarch64/o.le/echo-actuator
[perms=755] bin/sample-signal-publisher=$F/samples/sample-signal-publisher/nto-aarch64/le/sample-signal-publisher
[perms=755] bin/sample-signal-consumer=$F/samples/sample-signal-consumer/nto-aarch64/le/sample-signal-consumer
[perms=755] bin/qpp-secpol-start.sh=$OLDPWD/$S/qpp-secpol-start.sh
[perms=644] etc/qpp/signal_catalog.json=$F/signal-service/etc/signal_catalog.json
[perms=644] etc/qpp/echo-actuator.json=$F/connectors/echo-actuator/etc/echo-actuator.json
EOF
echo '[perms=555] /usr/libexec/sshd-auth=usr/libexec/sshd-auth' > local/snippets/ifs_files.custom
mkqnximage --type=qemu --arch=aarch64le --secpol=develop --ssh-ident=$HOME/.ssh/id_ed25519.pub --build
```

Boot it with the QEMU line from the companion codelab's "On Apple Silicon"
box, ssh forwarded to port 2250. Then, in an interactive session, teach it
two things: QPP at work, and what you will need on the secure image.

```console
ssh -p 2250 root@localhost
# qpp-secpol-start.sh; sleep 25
# pidin -f anJ | grep -E "qpp|sample|echo-act"
  757782 system/bin/qpp  ...  RECEIVE
# tail -4 /tmp/qpp-logs/publisher.log
...
	Wrote 2 bytes. Value: 2018
Finished Publisher Sample!
# cat /tmp/qpp-logs/start.log
qpp ready after 3 polls
control write ok
# slay -Q -s KILL qpp echo-actuator
# exit
```

Log in a second time and do what the secure system must also allow:
`md5sum /proc/boot/secpol.bin`, `pidin`, `slay -Q -s KILL
sample-signal-consumer`, then from the host `scp` a file up and down. Then
take what it learned:

```console
ssh -p 2250 root@localhost cat /dev/secpolgenerate/policy > $LAB/learned.secpol
```

Ours is `$S/learned-aarch64.secpol`, 501 lines, unedited.

---

## See what learning got wrong
Duration: 5:00

The learner wrote down whatever happened. Look for `qpp_t` in what it
allowed:

```console
grep -n 'channel_connect:.*qpp_t' $LAB/learned.secpol
```

```
217:    channel_connect:slogger_t,pipe_t,qpp_t
396:    channel_connect:qpp_t
403:    channel_connect:qpp_t
475:    channel_connect:slogger_t,devb_t,pipe_t,devc_pty_t,qpp_t
```

Lines 217, 396 and 403 belong to `echo_actuator_t`,
`sample_signal_consumer_t` and `sample_signal_publisher_t`: the contract's
three edges. Line 475 belongs to `user_root_t`, the root shell. In develop
mode its readiness probe and its write to `/dev/signal` worked, so the
learner made them a rule. A secure image built from this file would let the
shell into `qpp` for good. The learner also wrote its own `allow_attach
qpp_t { /dev/signal }`.

Run the check anyway:

```console
blueprint secpol -c $LAB/blueprint.yaml --check $LAB/learned.secpol
```

```
PASS: .../learned.secpol 0 errors, 0 warnings against .../blueprint.yaml
```

It passes, and that is the lesson of this step. `--check` compares the
policy with the processes in the contract, and the shell is not one of them.
A rule for a type the contract does not know is outside what it can judge.
So instead of editing the learned file by hand, rebuild every route to
`qpp_t` from the contract.

---

## Join the two and compile
Duration: 5:00

`$S/make-secure-policy.sh` takes the learned file and the contract's rules.
It removes every learned `qpp_t` from every `channel_connect` line and the
learned `allow_attach` for `qpp_t`, puts the contract's rules in their
place, and adds two rules by hand, each with a comment:

- `trace` for the root shell: `secpolgenerate` cannot learn tracing while it
  traces, as in the companion codelab.
- `gain_priv:channel_connect` for the root shell. The shell may no longer
  reach `qpp_t`, but it starts processes with `on -T` whose types may, and
  without this `secpolcompile` stops with `cannot be granted ability
  'settypeid:echo_actuator_t' as it would gain abilities: channel_connect:
  range`. The QNX guide names two ways out: `gain_priv`, used here, or
  starting the processes through `secpollaunch`. The narrower
  `gain_priv:channel:connect:qpp_t` is rejected (`bad permission name
  'connect'`).

```console
sh $S/make-secure-policy.sh $LAB/learned.secpol $LAB/qpp-contract.secpol > $LAB/secure.secpol
grep -c 'channel_connect:.*qpp_t' $LAB/secure.secpol      # 0: no learned route into qpp left
blueprint secpol -c $LAB/blueprint.yaml --check $LAB/secure.secpol
secpolcompile -o /tmp/secure.bin $LAB/secure.secpol && md5sum /tmp/secure.bin
```

```
PASS: .../secure.secpol 0 errors, 0 warnings against .../blueprint.yaml
9301366ad0b2b87cd86635497559937f  /tmp/secure.bin
```

Now the only `channel connect` rules into `qpp_t` are the contract's three.
With our learned file the result is byte for byte `$S/secure-aarch64.secpol`;
with yours, the md5 will differ. Write yours down.

---

## Boot it secure and prove which policy runs
Duration: 8:00

Same snippets, a new folder, `--secpol=secure`:

```console
mkdir -p $LAB/sec && cp -r $LAB/dev/local $LAB/sec/ && cd $LAB/sec
mkqnximage --type=qemu --arch=aarch64le --secpol=secure --policy=$LAB/secure.secpol \
  --ssh-ident=$HOME/.ssh/id_ed25519.pub --build
```

Boot it the same way with ssh on port 2251. When `serial.log` says
`Startup complete`:

```console
ssh -p 2251 root@localhost
# ls /dev/secpolgenerate
ls: /dev/secpolgenerate: No such file or directory
# md5sum /proc/boot/secpol.bin
9301366ad0b2b87cd86635497559937f  /proc/boot/secpol.bin
```

Nothing is learning, and the kernel runs the file you checked: the md5 on the
target is the md5 you wrote down on the host.

---

## Run QPP under it, in a kernel trace
Duration: 8:00

Start a 32 s trace, then the same start script:

```console
# tracelogger -w -s 32 -f /tmp/qpp-secure.kev >/tmp/tracelogger.log 2>&1 & sleep 1; qpp-secpol-start.sh; sleep 34
/system/bin/qpp-secpol-start.sh[17]: cannot create /dev/signal/Vehicle/ADAS/ABS/IsEnabled?control,text: Operation not permitted
# grep -c "Wrote" /tmp/qpp-logs/publisher.log
23
# grep -c "New value" /tmp/qpp-logs/consumer-poll.log
23
# tail -1 /tmp/qpp-logs/consumer-act.log
Finished Actuation Sample!
# cat /tmp/qpp-logs/start.log
qpp ready after 100 polls
```

QPP works: the publisher wrote 23 values, the consumer saw 23, the actuation
request went through. The shell did not: its write at the end of the script
was refused. Its readiness check at the start, `[ ! -e /dev/signal/Vehicle ]`,
is a connection to `qpp` too, so it never succeeded and the loop ran out at
100 polls (3 on the develop image). Try the shell by hand:

```console
# cat "/dev/signal/Vehicle/Cabin/Temperature?text"
cat: /dev/signal/Vehicle/Cabin/Temperature?text: Operation not permitted
# ls /dev/signal
ls: /dev/signal: Operation not permitted
# exit
```

Copy the trace to the host:

```console
scp -P 2251 root@localhost:/tmp/qpp-secure.kev $LAB/
```

---

## Find who was turned away
Duration: 5:00

The trace is in the repository too, so this step runs without a target:

```console
blueprint check $S/evidence/qpp-secure.kev.gz -c $LAB/blueprint.yaml
PYTHONPATH=. python $S/count-refusals.py $S/evidence/qpp-secure.kev.gz
```

```
PASS: qpp 0 errors, 0 warnings (demo/external/qpp/secpol/evidence/qpp-secure.kev.gz)
client                            pid  server       errno  count
sh                             704533  qpp              1     99
total refused ConnectAttach: 99
```

The contract holds on the secure run: the four QPP processes talked only along
its three edges, and the kernel refused none of their connections. Every
refusal in the trace, 99 of them, is one shell: its readiness polls and its
write. On the target, `traceprinter -f /tmp/qpp-secure.kev | grep -c
"CONNECT_ATTACH.*errno:1"` counts the same 99.

Use `$LAB/qpp-secure.kev` for your own run. Your count will differ, and it must
all be the shell.

---

## What you learned
Duration: 2:00

- A contract can be drafted from a service you did not write, from one
  healthy trace, without reading its code. What `init` leaves out matters as
  much as what it lists: here, the shell.
- The same contract gives the `channel connect` rules of a security policy.
  Learning gives the rest, and it also writes down whatever happened, here
  the shell's way into `qpp`. Rebuild every route to a contract type from the
  contract instead of trusting the learned ones.
- `blueprint secpol --check` judges only the processes in the contract.
  Removing learned routes is your job, and this codelab's script does it.
- md5 on the host against `/proc/boot/secpol.bin` on the target proves which
  policy the kernel runs. The kernel trace shows who it refused.

What this policy does not do: the root shell may still start any program as
one of the four QPP types with `on -T`, and that program may then reach `qpp`.
The policy separates the shell from `qpp`, not root from the types it may
set.

The full record of our run, with the console and both sessions, is in
[demo/external/qpp/secpol](https://github.com/DmitriyTopka/qnx-blueprint/tree/main/demo/external/qpp/secpol).
