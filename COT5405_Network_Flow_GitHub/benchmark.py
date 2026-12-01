"""Run the example and benchmark both schedulers without extra dependencies."""

import csv
from pathlib import Path
from statistics import median
from time import perf_counter

from print_scheduler import (
    build_network, edmonds_karp, recover_schedule, schedule_fcfs,
    schedule_max_flow, validate_inputs,
)
from sample_data import sample_case, synthetic_case


def benchmark_case(n, m, family, trials=5):
    rows = []
    for seed in range(trials):
        jobs, slots = synthetic_case(n, m, family, seed)
        # Input generation is outside the timers. Each solve gets a fresh graph.
        start = perf_counter()
        validate_inputs(jobs, slots)
        graph, p = build_network(jobs, slots)
        built = perf_counter()
        flow = edmonds_karp(graph, 0, len(graph) - 1)
        solved = perf_counter()
        optimal = recover_schedule(graph, jobs, slots)
        decoded = perf_counter()
        baseline = schedule_fcfs(jobs, slots)
        finished = perf_counter()

        if flow != len(optimal) or len(baseline) > flow:
            raise RuntimeError("Unexpected benchmark result")
        rows.append({
            "family": family, "jobs": n, "slots": m, "seed": seed,
            "pairs": p, "max_flow_jobs": flow, "fcfs_jobs": len(baseline),
            "gain_jobs": flow - len(baseline),
            "build_ms": 1000 * (built - start), "solve_ms": 1000 * (solved - built),
            "decode_ms": 1000 * (decoded - solved), "max_flow_ms": 1000 * (decoded - start),
            "fcfs_ms": 1000 * (finished - decoded),
            "work_proxy": n * m + (min(n, m) + 1) * (n + m + p),
        })
    return rows


def write_csv(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    jobs, slots = sample_case()
    for label, solver in (("Max flow", schedule_max_flow), ("FCFS", schedule_fcfs)):
        assignments = solver(jobs, slots)
        print(f"{label}: {len(assignments)} scheduled, {assignments}")

    raw = []
    summary = []
    for family in ("sparse", "dense"):
        for n, m in ((32, 32), (64, 64), (128, 128), (256, 256), (256, 64)):
            rows = benchmark_case(n, m, family)
            raw.extend(rows)
            result = {"family": family, "jobs": n, "slots": m, "trials": len(rows)}
            for key in rows[0]:
                if key not in ("family", "jobs", "slots", "seed"):
                    result[key] = median(row[key] for row in rows)
            summary.append(result)
            print(f"{family:6} {n:3}x{m:<3}  p={result['pairs']:5.0f}  "
                  f"jobs: {result['max_flow_jobs']:3.0f} vs {result['fcfs_jobs']:3.0f}  "
                  f"max flow: {result['max_flow_ms']:7.2f} ms  "
                  f"FCFS: {result['fcfs_ms']:6.2f} ms")

    directory = Path(__file__).resolve().parent
    write_csv(directory / "runtime_trials.csv", raw)
    write_csv(directory / "runtime_summary.csv", summary)


if __name__ == "__main__":
    main()
