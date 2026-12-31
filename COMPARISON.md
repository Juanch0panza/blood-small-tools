# Blood next to plain Python

One home PC: Ubuntu 24.04, 16 threads, Python 3.12.3, Blood 0.0.26 at `--opt 3`. December 31, 2026. The PC was busy
with other work, so the two versions took turns and these are middle times. Expect other numbers on yours, the gap matters more.

| Job | Python | Blood | Gap |
|---|---|---|---|
| squeeze, 300 lines | 24 ms | 2.3 ms | 10x |
| squeeze, 20,000 lines | 99 ms | 10 ms | 10x |
| squeeze, 1 million lines (72 MB) | 3.8 s | 0.38 s | 10x |
| notebook search, 6,359 notes | 72 ms | 23 ms | 3x |
| notebook rebuild, 6,359 notes | 665 ms | 470 ms | 1.4x |
| news, 6,360 notes | 295 ms | 113 ms | 2.6x |
| starting up on a tiny job | 24 to 32 ms | about 2 ms | over 10x |

| | Python | Blood |
|---|---|---|
| Memory: squeeze, 20,000 lines | 19 MB | 5 MB |
| Memory: news, 6,360 notes | 23 MB | 11 MB |
| Size of squeeze / notebook / news | 4 / 11 / 8 KB, plus Python itself | 175 / 466 / 367 KB, needs only the system C library |
| Code to read: squeeze / notebook / news | 4 / 11 / 8 KB | 8 / 23 / 12 KB |
| Build | none | about 1.5 s for squeeze |

What we took from it:

- **Blood is clearly worth it for squeeze.** It reads every letter, which is where Python is slow.
- **For the notes tools most of the time is opening files,** so the language matters less. Nobody feels 0.1 against 0.3 seconds.
- **Slow Python was often our Python.** The first notebook search took 740 ms. A better method in the same language took 72.
  So we tuned both before comparing.
- **The clever part isn't the language.** notebook finds the current note because it follows Supersedes. Python does that just as well.
- **Blood caught mistakes early.** It refused wrong types before anything ran, and once each tool built, it passed its tests first time.
  The cost is about twice as much code and a language that may change next week.
