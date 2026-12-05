# QPP under a security policy written from its contract

QPP (QNX POSIX Publish Subscribe, by BlackBerry, Apache-2.0) is the system in
`..`: a resource manager on `/dev/signal`, a publisher, a consumer and the
echo-actuator connector. We did not write it. Here it runs on a QNX 8.0
aarch64 image in `mkqnximage --secpol=secure` mode, where the kernel holds
every process to one policy file, and the rules for who may reach `qpp` come
from the contract in `../blueprint.yaml`.

Recorded on 5 December 2026 in QEMU (virt, aarch64), QNX SDP 8.0. The QPP
binaries are the unchanged aarch64 build from the same `make` as the x86_64
traces in `..`.

| File | What it is |
|---|---|
| `qpp-contract.secpol` | `blueprint secpol` from `../blueprint.yaml`: four types, `allow_attach` for `/dev/signal`, one `channel connect` rule per contract edge |
| `learned-aarch64.secpol` | `/dev/secpolgenerate/policy` from the develop image after the learning sessions below, unedited |
| `make-secure-policy.sh` | joins the two: takes every learned route to `qpp_t` out, puts the contract rules in, adds two rules by hand |
| `secure-aarch64.secpol` | its output, the policy the secure image was built with |
| `qpp-secpol-start.sh` | the start script the QPP traces were recorded with, with `on -T <type>` in front of each process |
| `count-refusals.py` | lists refused `ConnectAttach` calls in a trace by client, with Blueprint's own trace parser |
| `evidence/` | image options, `secpolcompile` checksums, the serial console, both sessions, Blueprint's output and the trace |

## What happened

**The policy comes from the contract.** The contract has three edges, all
into `qpp`. `blueprint secpol` turns them into three rules:

```
allow echo_actuator_t qpp_t:channel connect;
allow sample_signal_consumer_t qpp_t:channel connect;
allow sample_signal_publisher_t qpp_t:channel connect;
```

`make-secure-policy.sh` removes `qpp_t` from every `channel_connect` the
learner wrote, so in `secure-aarch64.secpol` these three lines are the only
way to reach `qpp`. `blueprint secpol --check` passes both the learned and the
final policy against the contract (`evidence/blueprint.txt`).

**The kernel runs that file.** `secpolcompile` gives
`9301366ad0b2b87cd86635497559937f` on the host (`evidence/secpolcompile.txt`),
and `md5sum /proc/boot/secpol.bin` on the running image gives the same
(`evidence/session-secure-aarch64.txt`). `/dev/secpolgenerate` does not exist
there: nothing is learning.

**QPP works under it.** In the secure session the whole start script ran
inside a 32 s kernel trace. The publisher finished (`Finished Publisher
Sample!`, 23 `Wrote` lines), the poll consumer saw 23 new values, the
actuation consumer wrote its request and finished, `qpp` and echo-actuator
stayed up. In the trace the kernel refused no `ConnectAttach` from any of the
four QPP processes: `blueprint check` passes, and `count-refusals.py` lists
one client only, the shell.

**The shell is refused.** The start script ends with a line from the shell,
not from a QPP process:

```
echo false > "/dev/signal/Vehicle/ADAS/ABS/IsEnabled?control,text"
```

It is there to give echo-actuator some work, it ran in every signal-mode trace in
`..`, and the contract leaves the shell out. QPP's own README shows the same
kind of use (`echo 28 > /dev/signal/Vehicle/Cabin/Temperature?text`). In
secure mode:

```
/system/bin/qpp-secpol-start.sh[17]: cannot create /dev/signal/Vehicle/ADAS/ABS/IsEnabled?control,text: Operation not permitted
# cat "/dev/signal/Vehicle/Cabin/Temperature?text"
cat: /dev/signal/Vehicle/Cabin/Temperature?text: Operation not permitted
# ls /dev/signal
ls: /dev/signal: Operation not permitted
```

The same script also waits for qpp with `[ ! -e /dev/signal/Vehicle ]` from
the shell. That check is a connection to qpp too, so under the policy it
never succeeds and the loop runs out: `qpp ready after 100 polls` (3 polls in
develop mode). All 99 refusals in the trace are this shell, pid 704533:
its readiness checks and its write. `traceprinter ... | grep -c
"CONNECT_ATTACH.*errno:1"` on the target counts the same 99.

## What learning got wrong, and what we added by hand

- **The learner wrote down the shell.** `learned-aarch64.secpol` gives
  `user_root_t` `channel_connect:...,qpp_t`, because in develop mode the
  shell's probe and write worked. A secure image built from the learned file
  would allow them for good. `blueprint secpol --check` does not flag it,
  because the shell is not a process in the contract; that is why the merge
  removes every learned route to `qpp_t` and keeps only the contract's.
- **`gain_priv:channel_connect` for the root shell.** With the shell no
  longer allowed into qpp, `secpolcompile` refuses the learned
  `settypeid:echo_actuator_t,...`: switching to those types would give the
  shell a connection it does not have
  (`cannot be granted ability 'settypeid:echo_actuator_t' as it would gain
  abilities: channel_connect: range`). The QNX guide names two ways out:
  `gain_priv`, used here, or starting the processes through `secpollaunch`.
  The narrower form `gain_priv:channel:connect:qpp_t` is rejected by
  `secpolcompile` (`bad permission name 'connect'`).
- **`trace` for the root shell**, as in the cockpit demo: secpolgenerate
  cannot learn tracing.
- **`allow_attach` was learned too.** QPP calls plain `resmgr_attach()`
  (`qpp/main.c:149`), and secpolgenerate still wrote `allow_attach qpp_t {
  /dev/signal }`. The merge takes the learned one out and keeps the one from
  `blueprint secpol --attach qpp=/dev/signal`.

What this policy does not do: the root shell may still start any program as
one of the four QPP types with `on -T`, and that program may then reach qpp.
The policy separates the shell from qpp, not root from the types it is
allowed to set.

## Reproduce

Host tools (`secpolcompile`, `mkqnximage`) ran in an x86_64 Linux container
that sees the lab folder at the same path, QEMU in an aarch64 one; see
`docs/codelab/qnx-secure-image.md`, "On Apple Silicon". `$LAB` is the lab
folder, `$QPP` the QPP build tree, `$KEY` an ssh public key, `$S` this folder.

```console
# 1. policy rules from the contract
blueprint secpol -c demo/external/qpp/blueprint.yaml --attach qpp=/dev/signal -o $S/qpp-contract.secpol

# 2. develop image: the four QPP binaries, both json files, the start script
#    (local/snippets/system_files.custom is in evidence/image-options-aarch64.txt)
cd $LAB/dev && mkqnximage --type=qemu --arch=aarch64le --secpol=develop --ssh-ident=$KEY --build
#    boot (QEMU line as in the codelab, ssh on port 2250), then on the target:
#      qpp-secpol-start.sh; sleep 25   ... and slay, pidin, md5sum, a second ssh login, scp both ways
#      cat /dev/secpolgenerate/policy > learned-aarch64.secpol

# 3. secure policy, check, compile
$S/make-secure-policy.sh $S/learned-aarch64.secpol $S/qpp-contract.secpol > $S/secure-aarch64.secpol
blueprint secpol -c demo/external/qpp/blueprint.yaml --check $S/secure-aarch64.secpol
secpolcompile -o /tmp/secure.bin $S/secure-aarch64.secpol && md5sum /tmp/secure.bin

# 4. secure image with the same snippets
cd $LAB/sec && mkqnximage --type=qemu --arch=aarch64le --secpol=secure \
  --policy=$S/secure-aarch64.secpol --ssh-ident=$KEY --build
#    boot (ssh on port 2251) and run the commands in evidence/session-secure-aarch64.txt

# 5. the trace
blueprint check qpp-secure.kev -c demo/external/qpp/blueprint.yaml
python $S/count-refusals.py qpp-secure.kev     # with the repository on PYTHONPATH
```

Only the aarch64 image was run. The x86_64 QPP image in `..` was built
without a policy, and on x86_64 the cockpit's secure image needed extra
`sshd_t` rules (`../../../cockpit/secpol/README.md`).

The one error on the publisher's edge in `evidence/blueprint.txt` is a
message qpp answered with an error, not a refusal; the same `1 errors` is in
`../blueprint.yaml`, from the trace without a policy.
