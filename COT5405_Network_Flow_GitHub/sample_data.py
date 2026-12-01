"""Illustrative and reproducible synthetic inputs, not UF queue records."""

from random import Random

from print_scheduler import Job, Slot


def sample_case():
    jobs = [
        Job("bracket", (80, 40, 25), False, {"MK4": 50, "XL": 45}),
        Job("wide-panel", (300, 300, 10), False, {"XL": 360}),
    ]
    slots = [
        Slot("XL-early", "XL-1", "XL", 0, 480),
        Slot("MK4-late", "MK4-1", "MK4", 30, 120),
    ]
    return jobs, slots


def synthetic_case(n, m, family, seed):
    rng = Random(seed)
    slots = []
    for i in range(m):
        # Assumed fleet of four printers. This is not a verified UF fleet count.
        printer = i % 4
        model = "XL" if printer == 0 else "MK4"
        start = i // 4 * 120
        length = 120 if family == "dense" else rng.choice((30, 60, 120))
        slots.append(Slot(f"slot-{i}", f"printer-{printer}", model, start, start + length))

    jobs = []
    for i in range(n):
        size = rng.choice((60, 150, 300)) if family == "dense" else rng.choice((150, 300))
        multi = rng.random() < (0.15 if family == "dense" else 0.40)
        minutes = rng.randint(25, 95) if family == "dense" else rng.randint(85, 145)
        jobs.append(Job(f"job-{i}", (size, size, size), multi,
                        {"MK4": minutes + 10, "XL": minutes}))
    return jobs, slots
