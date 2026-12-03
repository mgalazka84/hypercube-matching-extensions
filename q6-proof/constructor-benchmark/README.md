# Witness constructor benchmark for the 6-cube

The harness calls the same C++ function as the command-line witness constructor, with no modification to its search. From this benchmark directory, compile against the parent directory and pass the supplied example:

```sh
c++ -O3 -std=c++17 -I.. benchmark.cpp -o benchmark
./benchmark ../example_matching.txt > local-benchmark.csv
```

If the constructor is in another directory, pass that directory to the compiler with `-I` and the path to the example to the executable. The harness is single-threaded. On Linux, its standard error reports the measured process high-water resident set size in KiB. This includes the benchmark, the C++ runtime, stored input samples for deduplication, and the constructed cycles. It is not a measurement of extra memory attributable solely to the search.

## Inputs and measurement

The generator uses `std::mt19937` with seed 20261203 and an explicit shuffle. Each of the eight strata contains 1000 distinct matchings of its specified size. The procedure samples different parts of the input space and does not define a uniform distribution on matchings.

- At sizes 8 and 16, shuffle the edges of the cube and accept disjoint edges until the desired size is reached.
- For 24 edges, translate and permute the coordinates of the independent 16-vertex hole set given by the 64-bit mask `6996000000009669` (bit index equals vertex label). Find a perfect matching of the remaining vertices using a bipartite augmenting-path procedure with shuffled search orders. This stratum uses a single symmetry class of hole sets.
- For 28, 29, 30 and 31 edges, select even holes from a shuffled list. Select the same number of odd holes from a shuffled list omitting neighbors of the chosen even holes. Keep the instance if the search finds a perfect matching of the remaining vertices. With 32 edges, the same search uses the whole cube. All the generated matchings in these five strata and in the 24-edge stratum are maximal under edge addition.
- Three fixed controls use the empty matching, the perfect matching in coordinate zero, and `example_matching.txt`. The latter has 29 edges and uses all six directions.

The harness first warms up each input once. Each of five subsequent timed calls includes initialization, witness construction and the constructor’s own validation. A separate position-based checker validates every timed result outside its timed interval. The timer excludes input generation, parsing, program startup, warm-up, and the second check. Within each input take the median of five wall-clock durations, then report nearest-rank percentiles across the input medians in each stratum. The maximum is likewise the largest per-input median. The final CSV column fingerprints the generated input order with FNV-1a on the 64 mate labels (stored as mate + 1 in one byte per vertex, with zero for an uncovered vertex).

## Recorded run

Linux 6.18.64, x86-64, GCC 14.2.0 (Debian 14.2.0-19), `-O3 -std=c++17`, AMD EPYC 9V74, one logical CPU selected by `taskset -c 0`. The complete recorded table is `benchmark.csv`. The benchmark process reached 2184 KiB peak RSS. The reproducible inputs and fingerprint columns are independent of timing variation. No runtime guarantee for other inputs follows from these statistics.

## Worst-case bound for the implemented search

For a matching of size m, contraction gives b = 64 − m path blocks, counting every unmatched vertex as a one-vertex block. Fix the block containing zero first and fix its orientation when the block has two vertices; one of the two directions of any extending Hamilton cycle agrees. There are at most b−1 remaining levels. The first move has at most six options and every later current vertex has at least one already-used neighbor, hence at most five options. A complete unpruned pass visits at most 1 + 6(5^(b−1) − 1)/4 search nodes. There are also six preliminary passes limited to 2048 expanded nodes apiece. At each expanded node the code scans at most 64 candidate vertices and sorts at most six neighbors. Auxiliary storage for the cube and the search is O(64 + b) machine words, with a call stack of depth at most b and fixed-size random-generator state. This is a fixed-dimension bound for the witness construction. It does not bound the time needed to read arbitrary input text containing comments.
