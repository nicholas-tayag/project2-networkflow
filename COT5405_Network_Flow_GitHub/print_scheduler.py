"""Schedule a batch of approved, paid UF-inspired 3D print jobs."""

from collections import deque
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


Dimensions = Tuple[int, int, int]
# UF Marston's published build dimensions, in millimeters.
BUILD_MM = {"MK4": (250, 210, 220), "XL": (360, 360, 360)}
Assignment = Tuple[str, str]  # (job ID, slot ID)


@dataclass
class Job:
    id: str
    dimensions_mm: Dimensions  # Already oriented for the fit check.
    needs_complex_multicolor: bool
    minutes_by_model: Dict[str, int]  # Missing estimate means ineligible.


@dataclass
class Slot:
    id: str
    printer_id: str
    model: str
    start: int  # Minutes from the start of the planning window.
    end: int


@dataclass
class Edge:
    to: int
    reverse: int  # Index of the partner edge in graph[to].
    remaining: int


def validate_inputs(jobs: List[Job], slots: List[Slot]) -> None:
    """Check IDs, durations, and chronological nonoverlapping slots."""
    job_ids = set()
    for job in jobs:
        if job.id in job_ids:
            raise ValueError("Duplicate job ID: " + job.id)
        job_ids.add(job.id)
        if len(job.dimensions_mm) != 3 or min(job.dimensions_mm) <= 0:
            raise ValueError("A job needs three positive dimensions")
        if any(model not in BUILD_MM or minutes <= 0
               for model, minutes in job.minutes_by_model.items()):
            raise ValueError("Print times need a known model and positive minutes")

    slot_ids = set()
    last_slot = {}
    previous_start = -1
    for slot in slots:
        if slot.id in slot_ids:
            raise ValueError("Duplicate slot ID: " + slot.id)
        slot_ids.add(slot.id)
        if slot.model not in BUILD_MM or not 0 <= slot.start < slot.end:
            raise ValueError("A slot needs a known model and a valid time window")
        # Requiring chronological input keeps validation and FCFS setup linear.
        if slot.start < previous_start:
            raise ValueError("Provide slots in nondecreasing start-time order")
        previous_start = slot.start
        previous = last_slot.get(slot.printer_id)
        if previous and (previous.end > slot.start or previous.model != slot.model):
            raise ValueError("Slots overlap or models disagree on one printer")
        last_slot[slot.printer_id] = slot


def is_compatible(job: Job, slot: Slot) -> bool:
    """Check size, complex multicolor capability, and estimated print time."""
    minutes = job.minutes_by_model.get(slot.model)
    return (
        minutes is not None
        and minutes <= slot.end - slot.start
        and (not job.needs_complex_multicolor or slot.model == "XL")
        and all(size <= limit for size, limit
                in zip(job.dimensions_mm, BUILD_MM[slot.model]))
    )


def add_unit_edge(graph: List[List[Edge]], start: int, end: int) -> None:
    # Every original edge has capacity 1. A reverse residual edge starts at 0.
    graph[start].append(Edge(end, len(graph[end]), 1))
    graph[end].append(Edge(start, len(graph[start]) - 1, 0))


def build_network(jobs: List[Job], slots: List[Slot]) -> Tuple[List[List[Edge]], int]:
    """Return the residual adjacency list and the number of compatible pairs."""
    n, m = len(jobs), len(slots)
    sink = n + m + 1
    graph = [[] for _ in range(sink + 1)]
    pairs = 0

    for i, job in enumerate(jobs, start=1):
        add_unit_edge(graph, 0, i)
        for j, slot in enumerate(slots, start=n + 1):
            if is_compatible(job, slot):
                add_unit_edge(graph, i, j)
                pairs += 1

    for j in range(n + 1, sink):
        add_unit_edge(graph, j, sink)

    return graph, pairs


def bfs(graph: List[List[Edge]], source: int, sink: int
        ) -> Optional[List[Optional[Tuple[int, int]]]]:
    """Find a shortest residual path and record the incoming edge at each node."""
    parent = [None] * len(graph)
    parent[source] = (source, -1)  # Mark the source visited.
    queue = deque([source])

    while queue:
        node = queue.popleft()
        for index, edge in enumerate(graph[node]):
            if edge.remaining > 0 and parent[edge.to] is None:
                parent[edge.to] = (node, index)
                if edge.to == sink:
                    return parent
                queue.append(edge.to)

    return None


def edmonds_karp(graph: List[List[Edge]], source: int, sink: int) -> int:
    """Find the maximum flow in this unit-capacity network."""
    flow = 0
    while True:
        parent = bfs(graph, source, sink)
        if parent is None:
            return flow

        # Every positive residual capacity is 1, so push exactly one unit.
        node = sink
        while node != source:
            previous, index = parent[node]
            edge = graph[previous][index]
            edge.remaining -= 1
            graph[node][edge.reverse].remaining += 1
            node = previous
        flow += 1


def recover_schedule(graph: List[List[Edge]], jobs: List[Job],
                     slots: List[Slot]) -> List[Assignment]:
    first_slot = len(jobs) + 1
    after_slots = first_slot + len(slots)
    # A saturated original job-to-slot edge represents one scheduled print.
    return [
        (job.id, slots[edge.to - first_slot].id)
        for i, job in enumerate(jobs, start=1)
        for edge in graph[i]
        if first_slot <= edge.to < after_slots and edge.remaining == 0
    ]


def schedule_max_flow(jobs: List[Job], slots: List[Slot]) -> List[Assignment]:
    validate_inputs(jobs, slots)
    graph, _ = build_network(jobs, slots)
    edmonds_karp(graph, 0, len(graph) - 1)
    return recover_schedule(graph, jobs, slots)


def schedule_fcfs(jobs: List[Job], slots: List[Slot]) -> List[Assignment]:
    """Give each job, in queue order, the earliest free compatible slot."""
    validate_inputs(jobs, slots)
    used = set()
    assignments = []
    for job in jobs:
        for slot in slots:
            if slot.id not in used and is_compatible(job, slot):
                assignments.append((job.id, slot.id))
                used.add(slot.id)
                break
    return assignments
