"""Recompute the six #24415 c1 comparisons offline. No Lean or network needed."""

import argparse
import csv
import gzip
import hashlib
import json
import math
import sys
from collections import Counter, defaultdict, deque
from itertools import combinations
from pathlib import Path


DATA = Path(__file__).resolve().parent / "data"
LOCAL = "Mathlib.Analysis.Normed.Lp.ProdLp"
GRAPH = "f368c7d78c5d8157c0895a8eca679285314ea08e80bd4a9e1111f8d9e1c9b70f"
ROOTS = "a742969423b09d741cb6421e9ffd6eda4c7c878f0272d14817ff339bac26bf94"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def checked_bytes(path, digest):
    raw = path.read_bytes()
    check(hashlib.sha256(raw).hexdigest() == digest, f"SHA-256 mismatch in {path.name}")
    return raw


def read_graph(lines, side, local=LOCAL):
    """Keep all possible intermediates. Only unambiguous external theorems score."""
    owners = defaultdict(set)
    kinds = {}
    values, types = defaultdict(set), defaultdict(set)
    for row in lines:
        if not row.startswith(side + "\t"):
            continue
        _, name, home, kind, n, *edges = row.split("\t")
        n = int(n)
        check(0 <= n <= len(edges), f"bad edge count for {name}")
        check(kinds.setdefault(name, kind) == kind, f"conflicting declaration kinds for {name}")
        owners[name].add(home)
        values[name].update(edges[:n])
        types[name].update(edges[n:])
    theorems = {u for u in kinds if kinds[u] == "thmInfo"}
    endpoints = {u: next(iter(owners[u])) for u in theorems
                 if len(owners[u]) == 1 and local not in owners[u]}
    broad = {u: values[u] | types[u] for u in kinds}
    for u, edges in broad.items():
        check(edges <= kinds.keys(), f"unresolved reference from {u}")
    narrow = {u: values[u] & theorems for u in theorems}
    return {"T": narrow, "V": values, "E": broad}, endpoints


def reachable(adj, root):
    seen = {root}
    stack = [root]
    while stack:
        here = stack.pop()
        for child in adj[here]:
            if child not in seen:
                seen.add(child)
                stack.append(child)
    return seen


def propagate(adj, roots):
    """Second traversal. Send root bits down edges until no label changes."""
    bits = {r: 1 << i for i, r in enumerate(roots)}
    queue = deque(roots)
    while queue:
        node = queue.popleft()
        for child in adj[node]:
            old = bits.get(child, 0)
            if (old | bits[node]) != old:
                bits[child] = old | bits[node]
                queue.append(child)
    return bits


def demands(adj, endpoints, roots):
    check(set(roots) <= adj.keys(), "missing root")
    names, files = {}, {}
    labels = propagate(adj, roots)
    scored = set(endpoints)
    for i, root in enumerate(roots):
        names[root] = reachable(adj, root) & scored
        mask = 1 << i
        check(names[root] == {u for u in scored if labels.get(u, 0) & mask},
              f"root traversal and bit propagation disagree for {root}")
        files[root] = {endpoints[name] for name in names[root]}
    return {"name": names, "file": files}


def crossings(before, after, size):
    """Omit one label. A query succeeds at each root that does not need it."""
    scores = {k: (size - before[k], size - after[k]) for k in before.keys() | after.keys()}
    groups = defaultdict(list)
    for k, score in scores.items():
        groups[score].append(k)
    # Orient every strict reversal with the initially worse query first.
    found = set()
    for (s, t), (x, y) in combinations(sorted(groups), 2):
        if s < x and t > y:
            found.update((u, v, s, t, x, y) for u in groups[s, t] for v in groups[x, y])
    # Verify via individual queries. Two unchanged scores cannot cross.
    audit = set()
    for u, (s, t) in scores.items():
        if s == t:
            continue
        for v, (x, y) in scores.items():
            if s < x and t > y:
                audit.add((u, v, s, t, x, y))
            if s > x and t < y:
                audit.add((v, u, x, y, s, t))
    check(found == audit, "pair counts disagree")
    return sorted(found)


def compare(mode, unit, a, b, fixed, focus):
    changes = []
    changed = {r for r in a if a[r] != b[r]}
    for r in sorted(changed):
        for direction, items in (("removed", a[r] - b[r]), ("added", b[r] - a[r])):
            for item in sorted(items):
                changes.append(dict(mode=mode, unit=unit, root=r, side=focus.get(r, "other"),
                                    direction=direction, item=item))
    p, q = [Counter(x for r in fixed for x in demands[r]) for demands in (a, b)]
    universe = len(p.keys() | q.keys())
    switches = [dict(mode=mode, unit=unit, omitted1=u, omitted2=v,
                     base_1=s, split_1=t, base_2=x, split_2=y)
                for u, v, s, t, x, y in crossings(p, q, len(fixed))]
    summary = dict(mode=mode, unit=unit, before12=sum(len(a[r]) for r in focus),
                   after12=sum(len(b[r]) for r in focus),
                   loss12=sum(len(a[r] - b[r]) for r in focus),
                   gain12=sum(len(b[r] - a[r]) for r in focus),
                   changed12=len(changed & focus.keys()), before65=p.total(), after65=q.total(),
                   changed87=len(changed), universe65=universe,
                   pairs65=math.comb(universe, 2), strict65=len(switches))
    return summary, changes, switches


def verify_rows(path, observed):
    """Compare multisets including all names, sides, directions and scores."""
    with path.open(encoding="utf8", newline="") as f:
        expected = list(csv.DictReader(f, delimiter="\t"))

    def canonical(rows):
        return Counter(tuple(sorted((k, str(v)) for k, v in row.items())) for row in rows)

    check(canonical(observed) == canonical(expected), f"result mismatch in {path.name}")


def run(data=DATA):
    records = checked_bytes(data / "roots.tsv", ROOTS).decode().splitlines()
    roots = {row["root"]: row for row in csv.DictReader(records, delimiter="\t")}
    fixed = {r for r in roots if int(roots[r]["targets"]) > 0}
    focus = {r: row["side"] for r, row in roots.items() if row["side"] != "other"}
    check((len(roots), len(fixed), len(focus)) == (87, 65, 12) and focus.keys() <= fixed,
          "invalid sample")
    raw = checked_bytes(data / "values_c1.tsv.gz", GRAPH)
    lines = gzip.decompress(raw).decode().splitlines()
    actual, split = [read_graph(lines, side) for side in ("actual", "split")]
    # ComponentLoss compares the two demands using a common observation map.
    common = actual[1].keys() & split[1].keys()
    check(all(actual[1][x] == split[1][x] for x in common), "endpoint owner drift")
    summary, changes, switches = [], [], []
    for mode in "TVE":
        a, b = [demands(g[mode], targets, roots) for g, targets in (actual, split)]
        expected = fixed if mode == "T" else roots.keys()
        for side in (a, b):
            check({r for r in roots if side["name"][r]} == expected, f"sample drift in {mode}")
            if mode == "T":
                check(all(len(side["file"][r]) == int(roots[r]["targets"]) for r in roots),
                      "T module counts differ from the root ledger")
        for unit in ("name", "file"):
            row, delta, flips = compare(mode, unit, a[unit], b[unit], fixed, focus)
            summary.append(row)
            changes.extend(delta)
            switches.extend(flips)
    for label, result in (("incidence", summary), ("changes", changes), ("switches", switches)):
        verify_rows(data / f"expected_{label}.tsv", result)
    return dict(status="PASS", cache="c1", graph_sha256=GRAPH, roots=len(roots), fixed=len(fixed),
                corollaries=len(focus), summary=summary, changes=changes, switches=switches)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="print the complete verified record")
    args = parser.parse_args()
    try:
        result = run()
    except (ValueError, OSError, EOFError, csv.Error) as error:
        sys.exit(f"FAIL #24415 c1: {error}")
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
        return
    print("PASS #24415 c1 | frozen graph | 87 roots, 12 corollaries, 65 fixed clients")
    print("mode  unit   links on 12     lost   changed/87    strict/pairs on 65")
    for r in result["summary"]:
        print("{mode:4}  {unit:5}  {before12:5} -> {after12:5}  {loss12:4}   "
              "{changed87:3}/87         {strict65}/{pairs65:,}".format(**r))
    for r in result["switches"]:
        print("  {mode} {unit} | omit {omitted1} {base_1}->{split_1} vs "
              "omit {omitted2} {base_2}->{split_2}".format(**r))


if __name__ == "__main__":
    main()
