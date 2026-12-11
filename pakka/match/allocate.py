"""Fair shortlist: everyone gets one option before anyone gets a second. Min-cost max-flow, stdlib only.

One flow decides everything at once. Giving a worker their k-th option costs far more than giving someone else
their first, so the cheapest full flow is the most even one: it hands out the most options the seats allow,
and among those the fairest split (the lowest count is as high as it can be, then the next lowest, and so on).
Only then does the score matter, and only after that does a seeded hash settle exact ties, so the worker whose
name sorts first does not win every one of them.
"""
import hashlib
import math
from collections import deque

MAX_SHORTLIST = 10
SCORE_STEP = 1000  # scores are compared to the nearest 0.001


def _min_cost_flow(n, edges, source, sink):
    graph = [[] for _ in range(n)]
    for u, v, cap, cost in edges:
        graph[u].append([v, cap, cost, len(graph[v])])
        graph[v].append([u, 0, -cost, len(graph[u]) - 1])
    while True:
        dist = [None] * n
        dist[source] = 0
        parent = [None] * n
        queue, queued = deque([source]), {source}
        while queue:
            u = queue.popleft()
            queued.discard(u)
            for i, (v, cap, cost, _) in enumerate(graph[u]):
                if cap > 0 and (dist[v] is None or dist[u] + cost < dist[v]):
                    dist[v], parent[v] = dist[u] + cost, (u, i)
                    if v not in queued:
                        queue.append(v)
                        queued.add(v)
        if parent[sink] is None:
            return graph
        v = sink
        while v != source:
            u, i = parent[v]
            edge = graph[u][i]
            edge[1] -= 1
            graph[v][edge[3]][1] += 1
            v = u


def _tie(seed, worker, job):
    digest = hashlib.sha256(f"{seed}|{worker}|{job}".encode()).digest()
    return int.from_bytes(digest[:2], "big")


def _clean(pairs, seats, shortlist):
    if type(shortlist) is not int or not 1 <= shortlist <= MAX_SHORTLIST:
        raise ValueError(f"shortlist must be a whole number from 1 to {MAX_SHORTLIST}")
    room = {}
    for job, count in dict(seats).items():
        if type(count) is not int or count < 0:
            raise ValueError(f"seats for {job!r} must be a whole number, zero or more")
        room[job] = count
    best = {}
    for pair in pairs:
        worker, job, score = pair
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(score):
            raise ValueError(f"the score for {worker!r} and {job!r} must be a finite number")
        key = (worker, job)
        if key not in best or score > best[key]:  # a repeated pair counts once, at its best score
            best[key] = score
    return [(w, j, s) for (w, j), s in best.items() if room.get(j, 0) > 0], room


def allocate(pairs, seats, shortlist=3, seed="pakka"):
    """pairs: [(worker, job, score)]; seats: {job: open seats}. Returns sorted [(worker, job)].

    No pair is returned twice, no job gets more workers than it has seats, and no worker gets more than
    `shortlist` jobs. A job missing from `seats` has none. `seed` only breaks exact ties."""
    usable, room = _clean(pairs, seats, shortlist)
    if not usable:
        return []
    workers = sorted({w for w, _, _ in usable}, key=repr)
    jobs = sorted({j for _, j, _ in usable}, key=repr)
    top = max(s for _, _, s in usable)
    count = len(usable)
    scale = count * 65536 + 1
    score_cost = {(w, j): round((top - s) * SCORE_STEP) * scale + _tie(seed, w, j) for w, j, s in usable}

    # The k-th option for one worker costs more than anything the scores or ties could ever save.
    spread = (max(score_cost.values()) + 1) * count
    level = [0, spread]
    while len(level) < shortlist:
        level.append(level[-1] * (count + 1))

    worker_node = {w: 2 + i for i, w in enumerate(workers)}
    job_node = {j: 2 + len(workers) + i for i, j in enumerate(jobs)}
    edges = [(0, worker_node[w], 1, level[k]) for w in workers for k in range(shortlist)]
    edges += [(worker_node[w], job_node[j], 1, score_cost[(w, j)]) for w, j, _ in usable]
    edges += [(job_node[j], 1, room[j], 0) for j in jobs]
    graph = _min_cost_flow(2 + len(workers) + len(jobs), edges, 0, 1)

    chosen = []
    for w, j, _ in usable:
        for v, cap, _, _ in graph[worker_node[w]]:
            if v == job_node[j] and cap == 0:
                chosen.append((w, j))
                break
    return sorted(chosen, key=repr)
