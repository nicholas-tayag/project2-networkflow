# Scheduling 3D print jobs at UF's Marston Makerspace

COT5405 Project 2 — Network Flow, Nicholas Tayag.

This project maximizes the count of approved, paid print jobs scheduled in a
fixed planning window. It models a batch of ready jobs, one job per slot, and
nonoverlapping slots on each individual printer. It does not model batching
multiple jobs onto one bed, changing part orientation, slicing, splitting
prints, staff priorities, or arrival during the planning window.

UF's documented MK4 and XL build dimensions and complex multicolor capability
inform compatibility. Job times, printer counts, and slot windows in the sample
and benchmarks are illustrative. The sample uses a 300 × 300 mm panel to
demonstrate the benefit of keeping the larger printer available for
jobs that need it. Neither scheduler claims to reproduce UF's actual policy.

Sources:
- [UF Marston 3D printing process](https://makerspace.uflib.ufl.edu/services/3dprocess/)
- [UF Marston printer capabilities](https://makerspace.uflib.ufl.edu/services/3dprocess/3dfaq/)
- [UF Marston queue and priority policy](https://makerspace.uflib.ufl.edu/services/3dprocess/terms/)

## Run

From this directory, with Python 3.9 or later and no extra dependencies:

```sh
python3 -m unittest -v
python3 benchmark.py
```

The benchmark rewrites `runtime_trials.csv` and `runtime_summary.csv`. The
packaged plot is available as a PDF and PNG. To regenerate it, run
`python3 plot_runtime.py` in an environment with Matplotlib 3.6 or later.

## Use with new inputs

The core is in `print_scheduler.py`. Follow `sample_data.py` to create
`Job` and `Slot` lists. Supply jobs in queue order and slots in nondecreasing
start-time order. For equal slot start times, FCFS uses the supplied order.
A missing printer-model duration makes the job ineligible on that model.
Use integer minutes, dimensions in millimeters in the intended orientation, and
estimated slot occupancy times (include setup if it occupies that slot). Time
windows are half-open so consecutive slots on a printer can share an endpoint.
Both solvers return `(job_id, slot_id)` pairs. Jobs absent from the returned
pairs are unscheduled.

## Reduction and running time

Connect source to jobs, jobs to compatible slots, and slots to sink. All
original edges have capacity one. The adjacency-list entries for reverse
residual edges start at zero and allow a previous assignment to be undone.
A valid schedule of size k gives k unit paths. Conversely, a flow of value k
found by Edmonds–Karp is integral, so its unit job-to-slot edges give k
compatible bookings. The source and sink edges prevent double-booking.

With n jobs, m slots, and p compatible pairs, construction and validation cost
O(nm + n + m + p). The network has n+m+2 vertices and n+m+p original edges.
BFS and the subsequent update cost O(n+m+p) per search for nonempty instances.
Each successful search adds exactly one unit of flow, so there are at most
min(n,m) successful searches plus one unsuccessful search. Decoding takes at
most O(n+m+p). This gives the requested
O(nm + (min(n,m)+1)(n+m+p)) time bound, with O(n+m+p) auxiliary space.
FCFS takes O(nm+n+m) time in the worst case, including validation.

## What the experiments check

- The hand-worked case schedules two jobs with max flow and one with FCFS.
- The test suite checks all 512 three-by-three compatibility graphs against
  exhaustive search, plus 100 seeded scheduling cases and input edge cases.
- The runtime CSVs record five seeded instances per size and input family.
  The figure shows the balanced sizes. The two rectangular cases are in the
  CSVs. Timings were measured using Python 3.9.6 on arm64 macOS. Build time
  includes input validation, and total max-flow time includes schedule decoding.
- The work proxy is the input expression for the worst-case bound, not a
  count of observed edge visits. Measurements illustrate scaling on these
  instances and do not establish a worst-case bound.

## Recorded results

- `test_output.txt`: full verbose unit-test output.
- `benchmark_output.txt`: full benchmark output, including the worked example.
- `run_environment.txt`: interpreter, operating system, and plotting versions.
- `runtime_comparison.pdf`: vector figure ready to upload to Overleaf.
  The PNG is an alternate export of the same fresh data.

Each timing and job-count column is summarized independently across five seeds
per configuration. For scheduling gain, read `gain_jobs`, the median of the
paired per-seed differences, rather than subtracting the two count medians.
The plot shows balanced sizes only. The CSVs include the rectangular runs and
the separate construction, solve, and decoding times. The sample job named
`wide-panel` measures 300 × 300 × 10 mm.

In the verified run, max flow scheduled more jobs in 17 of 50 paired trials,
tied in 33, and never scheduled fewer. At dense 256 × 256, median counts were
214 versus 213 and median end-to-end times were 345.90 versus 2.26 ms
(max flow versus FCFS). The plot was regenerated from the same verified CSV
with overlapping minor x-axis labels removed. The raw measurements are unchanged.

![Runtime and jobs scheduled compared with FCFS](runtime_comparison.png)
