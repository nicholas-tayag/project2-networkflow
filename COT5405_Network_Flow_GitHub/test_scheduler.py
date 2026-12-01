import unittest
from random import Random

from print_scheduler import (
    Job, Slot, add_unit_edge, edmonds_karp, is_compatible,
    schedule_fcfs, schedule_max_flow,
)
from sample_data import sample_case


def brute_force(options, index=0, used=frozenset()):
    """Try skipping or assigning each job. Only used on tiny inputs."""
    if index == len(options):
        return 0
    best = brute_force(options, index + 1, used)
    for slot in options[index]:
        if slot not in used:
            best = max(best, 1 + brute_force(options, index + 1, used | {slot}))
    return best


class SchedulerTests(unittest.TestCase):
    def test_reroutes_bracket_off_xl(self):
        jobs, slots = sample_case()
        self.assertEqual(schedule_fcfs(jobs, slots), [("bracket", "XL-early")])
        self.assertEqual(schedule_max_flow(jobs, slots),
                         [("bracket", "MK4-late"), ("wide-panel", "XL-early")])

    def test_compatibility_boundaries(self):
        mk4 = Slot("a", "printer-a", "MK4", 10, 70)
        xl = Slot("b", "printer-b", "XL", 10, 70)
        self.assertTrue(is_compatible(Job("exact", (250, 210, 220), False, {"MK4": 60}), mk4))
        self.assertFalse(is_compatible(Job("large", (251, 210, 220), False, {"MK4": 60}), mk4))
        self.assertFalse(is_compatible(Job("slow", (40, 40, 40), False, {"MK4": 61}), mk4))
        self.assertFalse(is_compatible(Job("missing", (40, 40, 40), False, {"XL": 30}), mk4))
        color = Job("color", (40, 40, 40), True, {"MK4": 30, "XL": 40})
        self.assertFalse(is_compatible(color, mk4))
        self.assertTrue(is_compatible(color, xl))

    def test_empty_and_ineligible(self):
        jobs, slots = sample_case()
        for solver in (schedule_max_flow, schedule_fcfs):
            self.assertEqual(solver([], slots), [])
            self.assertEqual(solver(jobs, []), [])
            self.assertEqual(solver(jobs[1:], slots[1:]), [])

    def test_bad_slots_rejected(self):
        jobs, slots = sample_case()
        with self.assertRaisesRegex(ValueError, "overlap"):
            schedule_max_flow(jobs, slots + [Slot("c", "MK4-1", "MK4", 40, 90)])
        with self.assertRaisesRegex(ValueError, "start-time order"):
            schedule_max_flow(jobs, list(reversed(slots)))

    def test_all_512_three_by_three_graphs(self):
        # Exhaust all compatibility patterns, not just easy scheduling inputs.
        for mask in range(1 << 9):
            graph = [[] for _ in range(8)]
            options = []
            for i in range(3):
                add_unit_edge(graph, 0, i + 1)
                options.append([])
                for j in range(3):
                    if mask & (1 << (3 * i + j)):
                        add_unit_edge(graph, i + 1, j + 4)
                        options[i].append(j)
            for j in range(3):
                add_unit_edge(graph, j + 4, 7)
            self.assertEqual(edmonds_karp(graph, 0, 7), brute_force(options), mask)

    def test_seeded_small_schedules(self):
        rng = Random(2026)
        for case in range(100):
            jobs = [
                Job(f"job{i}", (rng.choice((50, 250, 300, 400)), 45, 40),
                    rng.choice((True, False)),
                    {"MK4": rng.randint(15, 90), "XL": rng.randint(15, 90)})
                for i in range(rng.randrange(7))
            ]
            slots = [
                Slot(f"slot{i}", f"printer{i}", rng.choice(("MK4", "XL")),
                     0, rng.randint(30, 75))
                for i in range(rng.randrange(7))
            ]
            options = [{slot.id for slot in slots if is_compatible(job, slot)} for job in jobs]
            allowed = {job.id: pairs for job, pairs in zip(jobs, options)}
            optimal = schedule_max_flow(jobs, slots)
            fcfs = schedule_fcfs(jobs, slots)
            self.assertEqual(len(optimal), brute_force(options), case)
            self.assertGreaterEqual(len(optimal), len(fcfs), case)
            for result in (optimal, fcfs):
                self.assertEqual(len(result), len({job for job, _ in result}), case)
                self.assertEqual(len(result), len({slot for _, slot in result}), case)
                self.assertTrue(all(slot in allowed[job] for job, slot in result), case)


if __name__ == "__main__":
    unittest.main()
