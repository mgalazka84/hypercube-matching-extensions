# Resources for the exhaustive interface audit

The timed run used the exhaustive runner, both C++ verification programs and the independent census from Git revision `84ce8e953d590c446a53413575250c80b8a0e953`. These programs and their reference CSV files are byte-identical in the revision containing this note. The newly added Burnside, endpoint, integer-programming and constructor experiments are timed separately when indicated in their instructions.

From the repository root on Linux with GNU Time, run:

```sh
/usr/bin/time -v python3 q6-proof/audit.py --jobs 4 --output checked-audit.csv
cmp checked-audit.csv q6-proof/audited.csv
```

| Measurement | Recorded run |
| --- | ---: |
| Wall time including compilation of all three C++ programs | 251.84 s |
| Cumulative user time | 1,003.35 s |
| Cumulative system time | 11.30 s |
| Largest single-process maximum resident set size | 117,460 KiB (114.71 MiB) |
| Greatest observed sum of concurrent RSS values for the audit process tree | 133,980 KiB (130.84 MiB) |
| Witness data streamed through pipes | 3,957,066,779 bytes |
| Exit status | 0 |

Machine: AMD EPYC 9V74, nine logical CPUs available, Linux 6.18.64 x86-64. Four concurrent generation/checking pipelines. CPython 3.12.16 and GCC 14.2.0 with `-O3` (C++17 for generator and stream checker, C++20 for the census). Timing used GNU Time 1.9. Total process-tree RSS was sampled 2,483 times at intervals of approximately 100 ms. Shared pages may be counted in more than one process and short peaks may fall between samples. The maximum sample occurred during compilation.

The run covered 59 types and 84,716,366 witnesses, including validation against the independent census. The output was byte-identical to the published `audited.csv`. The timing, counts and output digest are also recorded in [measurement-summary.json](measurement-summary.json).
