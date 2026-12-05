# Evidence: QPP on a secure QNX 8.0 aarch64 image

Recorded on 5 December 2026. Nothing is edited by hand except removing
carriage returns.

| File | What it is |
|---|---|
| `image-options-aarch64.txt` | `mkqnximage` options of the develop and the secure image (`OPT_SECPOL`, `OPT_POLICY`) and the files added to both |
| `secpolcompile.txt` | `secpolcompile` from SDP 8.0 compiling the three policies in `..`, and the md5 of the secure one |
| `serial-secure-aarch64.log` | the console of the secure boot, from `Loading security policy` to `Startup complete` |
| `session-learn-aarch64.txt` | the two learning sessions on the develop image |
| `session-secure-aarch64.txt` | the session on the secure image: md5 of `/proc/boot/secpol.bin`, the QPP run in a trace, the refused shell |
| `blueprint.txt` | `blueprint secpol`, `blueprint secpol --check`, `blueprint check` on the trace, `count-refusals.py`, and the edges `blueprint init` finds in the trace |
| `qpp-secure.kev.gz` | the 32 s kernel trace from the secure session |

## What to look for

| | value |
|---|---|
| md5 of `secure-aarch64.secpol` compiled on the host | `9301366ad0b2b87cd86635497559937f` |
| md5 of `/proc/boot/secpol.bin` on the target | `9301366ad0b2b87cd86635497559937f` |
| `/dev/secpolgenerate` on the target | absent |
| refused `ConnectAttach` from qpp, echo-actuator, publisher, consumer | 0 |
| refused `ConnectAttach` from the shell to qpp | 99 (Blueprint and `traceprinter` agree) |
| edges in the secure trace (`blueprint init`) | the three in the contract, no others between the four processes |
