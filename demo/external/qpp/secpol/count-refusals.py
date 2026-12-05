"""Count ConnectAttach calls the kernel refused in a trace, by client and server.

    python count-refusals.py TRACE.kev

Reads the trace with Blueprint's own parser (blueprint.kev, blueprint.ipc),
the same data `blueprint check` uses for its kernel-denied check, but lists
every client, also the ones outside the contract, which that check skips.
"""
import collections
import sys

from blueprint import ipc, kev

model = ipc.build(kev.read(sys.argv[1]))
counts = collections.Counter()
for t, pid, tid, server_pid, chid, errno, index in model.refused:
    counts[(model.name(pid), pid, model.name(server_pid), errno)] += 1
print(f"{'client':<28}{'pid':>9}  {'server':<12}{'errno':>6}{'count':>7}")
for (client, pid, server, errno), n in sorted(counts.items()):
    print(f"{client:<28}{pid:>9}  {server:<12}{errno:>6}{n:>7}")
print(f"total refused ConnectAttach: {sum(counts.values())}")
