"""Optional: make report-ready figures from the measured benchmark CSV."""

import csv
from pathlib import Path

import matplotlib.pyplot as plt


def main():
    directory = Path(__file__).resolve().parent
    with (directory / "runtime_summary.csv").open() as stream:
        rows = list(csv.DictReader(stream))

    fig, (timing, gain) = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for family, color in (("sparse", "#006d77"), ("dense", "#a84317")):
        subset = [row for row in rows if row["family"] == family and row["jobs"] == row["slots"]]
        sizes = [int(row["jobs"]) for row in subset]
        timing.loglog(sizes, [float(row["max_flow_ms"]) for row in subset],
                      "o-", color=color, label=f"Max flow, {family}")
        timing.loglog(sizes, [float(row["fcfs_ms"]) for row in subset],
                      "s--", color=color, label=f"FCFS, {family}")
        gain.plot(sizes, [float(row["gain_jobs"]) for row in subset],
                  "o-", color=color, label=family.capitalize())

    timing.set(title="Median end-to-end runtime", ylabel="Milliseconds")
    gain.set(title="Median scheduling gain", ylabel="Additional jobs vs. FCFS")
    for axis in (timing, gain):
        axis.set_xlabel("Jobs and slots (equal counts)")
        axis.set_xticks([32, 64, 128, 256], labels=["32", "64", "128", "256"])
        axis.grid(axis="y", alpha=0.25)
        axis.legend(frameon=False)
    # Explicit major ticks are enough. Suppress extra log-scale x labels.
    timing.tick_params(axis="x", which="minor", bottom=False, labelbottom=False)
    for extension in ("pdf", "png"):
        fig.savefig(directory / f"runtime_comparison.{extension}", dpi=180)


if __name__ == "__main__":
    main()
