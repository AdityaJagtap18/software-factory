import json, sys
from collections import Counter, defaultdict

graph = json.load(open(sys.argv[1], encoding="utf-8"))
schema = json.load(open(sys.argv[2], encoding="utf-8"))
nodes, edges = graph["nodes"], graph["edges"]
node_ids = {n["id"] for n in nodes}

# validation
errors, warnings = [], []
seen_n, seen_e = set(), set()
for n in nodes:
    if n["id"] in seen_n: errors.append(f"duplicate node id {n['id']}")
    seen_n.add(n["id"])
    if n["type"] not in schema["node_types"]: errors.append(f"unknown node type {n['type']} on {n['id']}")
    for f in schema["required_node_fields"]:
        if f not in n: errors.append(f"node {n['id']} missing field {f}")
for e in edges:
    if e["id"] in seen_e: errors.append(f"duplicate edge id {e['id']}")
    seen_e.add(e["id"])
    if e["source"] not in node_ids: errors.append(f"edge {e['id']} source missing: {e['source']}")
    if e["target"] not in node_ids: errors.append(f"edge {e['id']} target missing: {e['target']}")
    if e["relationship"] not in schema["relationship_types"]: errors.append(f"unknown relationship {e['relationship']} on {e['id']}")
    for f in schema["required_edge_fields"]:
        if f not in e: errors.append(f"edge {e['id']} missing field {f}")

low_conf_nodes = [n["id"] for n in nodes if n["confidence"] < 0.75]
no_evidence_nodes = [n["id"] for n in nodes if not n.get("evidence")]
if no_evidence_nodes:
    warnings.append(f"{len(no_evidence_nodes)} nodes have no explicit evidence array (rely on source_files/notes instead): {no_evidence_nodes}")

# connectivity
degree = Counter()
adj = defaultdict(set)
for e in edges:
    degree[e["source"]] += 1
    degree[e["target"]] += 1
    adj[e["source"]].add(e["target"])
    adj[e["target"]].add(e["source"])

isolated = sorted(nid for nid in node_ids if degree[nid] == 0)
if isolated:
    warnings.append(f"{len(isolated)} isolated node(s): {isolated}")

top_connected = sorted(degree.items(), key=lambda kv: -kv[1])[:15]

# simple cycle detection (directed) via DFS over DEPENDS_ON/CALLS edges only
dep_adj = defaultdict(list)
for e in edges:
    if e["relationship"] in ("DEPENDS_ON", "CALLS"):
        dep_adj[e["source"]].append(e["target"])

def find_cycles():
    WHITE, GRAY, BLACK = 0, 1, 2
    color = defaultdict(int)
    cycles = []
    def dfs(u, path):
        color[u] = GRAY
        path.append(u)
        for v in dep_adj.get(u, []):
            if color[v] == GRAY:
                idx = path.index(v)
                cycles.append(path[idx:] + [v])
            elif color[v] == WHITE:
                dfs(v, path)
        path.pop()
        color[u] = BLACK
    for n in node_ids:
        if color[n] == WHITE:
            dfs(n, [])
    return cycles

cycles = find_cycles()
if cycles:
    warnings.append(f"{len(cycles)} potential circular dependency chain(s) found in DEPENDS_ON/CALLS edges: {cycles[:5]}")

# dependency depth (longest path in dep_adj, DAG assumption aside from reported cycles)
def longest_path():
    memo = {}
    visiting = set()
    def depth(n):
        if n in memo: return memo[n]
        if n in visiting: return 0
        visiting.add(n)
        d = 0
        for v in dep_adj.get(n, []):
            d = max(d, 1 + depth(v))
        visiting.discard(n)
        memo[n] = d
        return d
    return max((depth(n) for n in node_ids), default=0)

max_depth = longest_path()

stats = {
    "schema_version": graph["schema_version"],
    "total_nodes": len(nodes),
    "total_edges": len(edges),
    "node_counts_by_type": dict(Counter(n["type"] for n in nodes)),
    "node_counts_by_category": dict(Counter(n["category"] for n in nodes)),
    "relationship_counts_by_type": dict(Counter(e["relationship"] for e in edges)),
    "implementation_status_distribution_nodes": dict(Counter(n["implementation_status"] for n in nodes)),
    "implementation_status_distribution_edges": dict(Counter(e["implementation_status"] for e in edges)),
    "implemented_vs_planned": {
        "implemented": sum(1 for n in nodes if n["implementation_status"] == "IMPLEMENTED"),
        "partially_implemented": sum(1 for n in nodes if n["implementation_status"] == "PARTIALLY_IMPLEMENTED"),
        "planned": sum(1 for n in nodes if n["implementation_status"] == "PLANNED"),
        "unverified": sum(1 for n in nodes if n["implementation_status"] == "UNVERIFIED"),
    },
    "low_confidence_nodes_count": len(low_conf_nodes),
    "low_confidence_nodes": low_conf_nodes,
    "isolated_nodes": isolated,
    "most_connected_nodes": [{"id": nid, "degree": d} for nid, d in top_connected],
    "max_dependency_depth": max_depth,
    "potential_circular_dependencies": cycles,
    "validation": {
        "errors": errors,
        "warnings": warnings,
        "passed": len(errors) == 0,
    },
}

with open(sys.argv[3], "w", encoding="utf-8") as f:
    json.dump(stats, f, indent=2)

print("errors:", len(errors), "warnings:", len(warnings))
print(json.dumps(stats["node_counts_by_type"], indent=2))
