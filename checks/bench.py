"""bench.py INPUT_FILE RUNS -- CMD_A... -- CMD_B...   Takes turns, so a busy PC slows both the same. Prints middle times and peak memory."""
import os, statistics, sys, time
a = sys.argv; src, runs = a[1], int(a[2]); rest = a[4:]; cut = rest.index("--"); cmds = [rest[:cut], rest[cut + 1:]]
t = [[], []]; mem = [0, 0]
for i in range(runs * 2):
    k = i % 2; s = time.perf_counter(); pid = os.fork()
    if pid == 0:
        os.dup2(os.open(src, os.O_RDONLY), 0); os.dup2(os.open("/dev/null", os.O_WRONLY), 1); os.execvp(cmds[k][0], cmds[k])
    _, st, ru = os.wait4(pid, 0); t[k].append((time.perf_counter() - s) * 1000); mem[k] = max(mem[k], ru.ru_maxrss)
for k in (0, 1): print(f"{' '.join(cmds[k])[:50]:50} middle {statistics.median(t[k]):8.1f} ms   best {min(t[k]):8.1f}   memory {mem[k] / 1024:6.1f} MB")
