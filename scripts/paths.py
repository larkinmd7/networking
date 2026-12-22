"""Rank bounded, simple person-to-person paths from local JSON on stdin."""

import json
import sys
from collections import defaultdict
from heapq import heappop, heappush
from itertools import count

LEVEL = {"direct": 0, "reported": 1, "project": 2, "lead": 3}
BUDGET = 50000


def label(obj, key):
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Expected nonempty string: {key}")
    return value.strip()


def search(data):
    if not isinstance(data, dict) or not isinstance(data.get("edges"), list):
        raise ValueError("Expected object with edges array")
    start, target = label(data, "start"), label(data, "target")
    if start == target:
        raise ValueError("Choose distinct endpoints")
    depth, limit = data.get("max_hops", 5), data.get("limit", 3)
    for value, bound in [(depth, 12), (limit, 100)]:
        if type(value) is not int or not 1 <= value <= bound:
            raise ValueError("Expected max_hops 1..12 and limit 1..100")

    graph = defaultdict(dict)
    for edge in data["edges"]:
        if not isinstance(edge, dict) or type(edge.get("one_way", False)) is not bool:
            raise ValueError("Invalid edge or one_way flag")
        a, b, kind, ref = (label(edge, k) for k in ("a", "b", "kind", "ref"))
        if a == b or kind not in LEVEL:
            raise ValueError("Invalid endpoints or relationship")
        if kind == "lead":
            continue
        for src, dst in [(a, b)] if edge.get("one_way") else [(a, b), (b, a)]:
            if dst in graph[src]:
                raise ValueError("Consolidate duplicate pair evidence first")
            graph[src][dst] = {"kind": kind, "ref": ref}

    # Every extension can only increase the lexicographic cost.
    order = count()
    queue = [((0, 0, 0), next(order), [start], [])]
    routes = []
    while queue and len(routes) < limit:
        (worst, weak, hops), _, path, evidence = heappop(queue)
        if path[-1] == target:
            routes.append(dict(path=path, confirmed=worst == 0, evidence=evidence))
            continue
        if hops >= depth:
            continue
        for person, proof in graph[path[-1]].items():
            if person in path:
                continue
            order_id = next(order)
            if order_id > BUDGET:
                return dict(routes=routes, truncated=True, max_hops=depth)
            level = LEVEL[proof["kind"]]
            cost = (max(worst, level), weak + (level > 0), hops + 1)
            heappush(queue, (cost, order_id, path + [person], evidence + [proof]))
    return dict(routes=routes, truncated=bool(queue), max_hops=depth)


if __name__ == "__main__":
    try:
        print(json.dumps(search(json.load(sys.stdin)), ensure_ascii=False))
    except (ValueError, RecursionError) as exc:
        sys.exit(f"Invalid graph: {exc}")
