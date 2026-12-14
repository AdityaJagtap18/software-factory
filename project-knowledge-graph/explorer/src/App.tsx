import { useEffect, useMemo, useRef, useState } from "react";
import cytoscape, { Core, ElementDefinition } from "cytoscape";
import { GraphData, GraphNode, GraphEdge, CATEGORY_COLORS, STATUS_BORDER, VIEW_PRESETS } from "./types";

const TOP_LEVEL_TYPES = new Set(["Project", "SubProject", "Subsystem"]);

function nodeToElement(n: GraphNode): ElementDefinition {
  const border = STATUS_BORDER[n.implementation_status] ?? { style: "solid", color: "#9ca3af" };
  return {
    data: {
      id: n.id,
      label: n.name,
      kind: "node",
      type: n.type,
      category: n.category,
      status: n.implementation_status,
      confidence: n.confidence,
      color: CATEGORY_COLORS[n.category] ?? "#64748b",
      borderStyle: border.style,
      borderColor: border.color,
      warn: n.implementation_status === "UNVERIFIED",
    },
  };
}

function edgeToElement(e: GraphEdge): ElementDefinition {
  return {
    data: {
      id: e.id,
      source: e.source,
      target: e.target,
      label: e.relationship,
      kind: "edge",
      confidence: e.confidence,
      status: e.implementation_status,
    },
  };
}

type SearchIndexEntry = { node: GraphNode; haystack: string };

export default function App() {
  const [graph, setGraph] = useState<GraphData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const cyRef = useRef<Core | null>(null);
  const containerRef = useRef<HTMLDivElement | null>(null);

  const [visibleIds, setVisibleIds] = useState<Set<string> | null>(null); // null = top-level only, computed lazily
  const [selected, setSelected] = useState<{ kind: "node" | "edge"; id: string } | null>(null);
  const [search, setSearch] = useState("");
  const [activeView, setActiveView] = useState("all");
  const [typeFilter, setTypeFilter] = useState<string | null>(null);
  const [statusFilter, setStatusFilter] = useState<string | null>(null);
  const [minConfidence, setMinConfidence] = useState(0);
  const [pathStart, setPathStart] = useState("");
  const [pathEnd, setPathEnd] = useState("");
  const [pathResult, setPathResult] = useState<string[] | null>(null);

  useEffect(() => {
    fetch("/data/project_graph.json")
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .then((data: GraphData) => setGraph(data))
      .catch((e) => setError(String(e)));
  }, []);

  const nodeById = useMemo(() => {
    const m = new Map<string, GraphNode>();
    graph?.nodes.forEach((n) => m.set(n.id, n));
    return m;
  }, [graph]);

  const edgesBySource = useMemo(() => {
    const m = new Map<string, GraphEdge[]>();
    graph?.edges.forEach((e) => {
      if (!m.has(e.source)) m.set(e.source, []);
      m.get(e.source)!.push(e);
    });
    return m;
  }, [graph]);

  const edgesByTarget = useMemo(() => {
    const m = new Map<string, GraphEdge[]>();
    graph?.edges.forEach((e) => {
      if (!m.has(e.target)) m.set(e.target, []);
      m.get(e.target)!.push(e);
    });
    return m;
  }, [graph]);

  const searchIndex = useMemo<SearchIndexEntry[]>(() => {
    if (!graph) return [];
    return graph.nodes.map((node) => ({
      node,
      haystack: [
        node.id,
        node.name,
        node.description,
        ...(node.source_files ?? []),
        ...(node.technologies ?? []),
        ...(node.tags ?? []),
      ]
        .join(" ")
        .toLowerCase(),
    }));
  }, [graph]);

  const searchResults = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return [];
    return searchIndex.filter((e) => e.haystack.includes(q)).slice(0, 20);
  }, [search, searchIndex]);

  const allTypes = useMemo(() => Array.from(new Set(graph?.nodes.map((n) => n.type) ?? [])).sort(), [graph]);
  const allStatuses = useMemo(
    () => Array.from(new Set(graph?.nodes.map((n) => n.implementation_status) ?? [])).sort(),
    [graph]
  );

  // Determine which nodes are currently shown given view + filters + expansion state.
  const shownNodeIds = useMemo(() => {
    if (!graph) return new Set<string>();
    let base: Set<string>;
    if (visibleIds) {
      base = new Set(visibleIds);
    } else {
      base = new Set(graph.nodes.filter((n) => TOP_LEVEL_TYPES.has(n.type)).map((n) => n.id));
    }
    const preset = VIEW_PRESETS[activeView];
    let candidate = graph.nodes;
    if (preset && activeView !== "all") {
      candidate = candidate.filter(
        (n) => (preset.types?.includes(n.type) ?? false) || (preset.categories?.includes(n.category) ?? false)
      );
      base = new Set(candidate.map((n) => n.id));
    }
    let result = new Set(base);
    result.forEach((id) => {
      const n = nodeById.get(id);
      if (!n) return;
      if (typeFilter && n.type !== typeFilter) result.delete(id);
      else if (statusFilter && n.implementation_status !== statusFilter) result.delete(id);
      else if (n.confidence < minConfidence) result.delete(id);
    });
    return result;
  }, [graph, visibleIds, activeView, typeFilter, statusFilter, minConfidence, nodeById]);

  const shownEdges = useMemo(() => {
    if (!graph) return [];
    return graph.edges.filter((e) => shownNodeIds.has(e.source) && shownNodeIds.has(e.target));
  }, [graph, shownNodeIds]);

  // Render into cytoscape
  useEffect(() => {
    if (!graph || !containerRef.current) return;
    const elements: ElementDefinition[] = [
      ...graph.nodes.filter((n) => shownNodeIds.has(n.id)).map(nodeToElement),
      ...shownEdges.map(edgeToElement),
    ];
    if (!cyRef.current) {
      cyRef.current = cytoscape({
        container: containerRef.current,
        elements,
        style: [
          {
            selector: "node",
            style: {
              label: "data(label)",
              "background-color": "data(color)",
              "border-width": 2.5,
              "border-style": "data(borderStyle)" as any,
              "border-color": "data(borderColor)",
              color: "#111827",
              "font-size": 10,
              "text-wrap": "wrap",
              "text-max-width": "90px",
              width: 34,
              height: 34,
              "text-valign": "bottom",
              "text-margin-y": 4,
            },
          },
          {
            selector: "node[?warn]",
            style: { "border-color": "#dc2626", "border-width": 3.5 },
          },
          {
            selector: "edge",
            style: {
              width: 1.4,
              "line-color": "#94a3b8",
              "target-arrow-color": "#94a3b8",
              "target-arrow-shape": "triangle",
              "curve-style": "bezier",
              "font-size": 7,
              label: "data(label)",
              color: "#475569",
              "text-background-color": "#ffffff",
              "text-background-opacity": 0.85,
            },
          },
          { selector: ".faded", style: { opacity: 0.12 } },
          { selector: ".highlighted", style: { "line-color": "#2563eb", "target-arrow-color": "#2563eb", width: 2.8, opacity: 1 } },
          { selector: ".highlighted-node", style: { "border-color": "#2563eb", "border-width": 4 } },
          { selector: ".path-edge", style: { "line-color": "#16a34a", "target-arrow-color": "#16a34a", width: 3.2 } },
          { selector: ".path-node", style: { "border-color": "#16a34a", "border-width": 4 } },
        ],
        layout: { name: "cose", animate: false, padding: 30 } as any,
      });
      cyRef.current.on("tap", "node", (evt) => setSelected({ kind: "node", id: evt.target.id() }));
      cyRef.current.on("tap", "edge", (evt) => setSelected({ kind: "edge", id: evt.target.id() }));
      cyRef.current.on("tap", (evt) => {
        if (evt.target === cyRef.current) setSelected(null);
      });
    } else {
      cyRef.current.elements().remove();
      cyRef.current.add(elements);
      cyRef.current.layout({ name: "cose", animate: false, padding: 30 } as any).run();
    }
  }, [graph, shownNodeIds, shownEdges]);

  function expandNode(id: string) {
    const outs = edgesBySource.get(id) ?? [];
    const ins = edgesByTarget.get(id) ?? [];
    const neighborIds = new Set<string>([...outs.map((e) => e.target), ...ins.map((e) => e.source)]);
    setVisibleIds((prev) => {
      const base = prev ? new Set(prev) : new Set(shownNodeIds);
      base.add(id);
      neighborIds.forEach((n) => base.add(n));
      return base;
    });
  }

  function collapseNode(id: string) {
    const outs = edgesBySource.get(id) ?? [];
    const ins = edgesByTarget.get(id) ?? [];
    const neighborIds = new Set<string>([...outs.map((e) => e.target), ...ins.map((e) => e.source)]);
    setVisibleIds((prev) => {
      const base = prev ? new Set(prev) : new Set(shownNodeIds);
      neighborIds.forEach((n) => {
        if (!TOP_LEVEL_TYPES.has(nodeById.get(n)?.type ?? "")) base.delete(n);
      });
      return base;
    });
  }

  function focusNode(id: string) {
    if (!cyRef.current) return;
    if (!shownNodeIds.has(id)) expandNode(id);
    setTimeout(() => {
      const ele = cyRef.current?.getElementById(id);
      if (ele && ele.length) {
        cyRef.current?.elements().removeClass("faded highlighted highlighted-node path-edge path-node");
        cyRef.current?.animate({ center: { eles: ele }, zoom: 1.4 }, { duration: 300 });
        ele.addClass("highlighted-node");
      }
    }, 50);
    setSelected({ kind: "node", id });
  }

  function highlightDirection(id: string, dir: "in" | "out" | "all") {
    if (!cyRef.current) return;
    cyRef.current.elements().addClass("faded").removeClass("highlighted highlighted-node path-edge path-node");
    const relevant =
      dir === "out" ? edgesBySource.get(id) ?? [] : dir === "in" ? edgesByTarget.get(id) ?? [] : [...(edgesBySource.get(id) ?? []), ...(edgesByTarget.get(id) ?? [])];
    relevant.forEach((e) => {
      const edgeEle = cyRef.current?.getElementById(e.id);
      edgeEle?.removeClass("faded").addClass("highlighted");
      cyRef.current?.getElementById(e.source).removeClass("faded");
      cyRef.current?.getElementById(e.target).removeClass("faded");
    });
    cyRef.current.getElementById(id).removeClass("faded").addClass("highlighted-node");
  }

  function clearHighlight() {
    cyRef.current?.elements().removeClass("faded highlighted highlighted-node path-edge path-node");
  }

  function findPath() {
    if (!graph || !pathStart || !pathEnd) return;
    const adj = new Map<string, string[]>();
    graph.edges.forEach((e) => {
      if (!adj.has(e.source)) adj.set(e.source, []);
      adj.get(e.source)!.push(e.target);
    });
    const queue: string[][] = [[pathStart]];
    const seen = new Set([pathStart]);
    let found: string[] | null = null;
    while (queue.length) {
      const path = queue.shift()!;
      const last = path[path.length - 1];
      if (last === pathEnd) {
        found = path;
        break;
      }
      for (const next of adj.get(last) ?? []) {
        if (!seen.has(next)) {
          seen.add(next);
          queue.push([...path, next]);
        }
      }
    }
    setPathResult(found);
    if (found) {
      setVisibleIds(new Set(found));
      setTimeout(() => {
        cyRef.current?.elements().removeClass("faded highlighted highlighted-node");
        for (let i = 0; i < found!.length - 1; i++) {
          const edge = graph.edges.find((e) => e.source === found![i] && e.target === found![i + 1]);
          if (edge) cyRef.current?.getElementById(edge.id).addClass("path-edge");
          cyRef.current?.getElementById(found![i]).addClass("path-node");
        }
        cyRef.current?.getElementById(found![found!.length - 1]).addClass("path-node");
        cyRef.current?.fit(undefined, 40);
      }, 80);
    }
  }

  function resetView() {
    setVisibleIds(null);
    setSelected(null);
    setTypeFilter(null);
    setStatusFilter(null);
    setMinConfidence(0);
    setActiveView("all");
    setPathResult(null);
    clearHighlight();
    setTimeout(() => cyRef.current?.fit(undefined, 40), 100);
  }

  function exportFullJson() {
    download("project_graph_full.json", JSON.stringify(graph, null, 2));
  }

  function exportFilteredJson() {
    if (!graph) return;
    const nodes = graph.nodes.filter((n) => shownNodeIds.has(n.id));
    download("project_graph_filtered.json", JSON.stringify({ ...graph, nodes, edges: shownEdges }, null, 2));
  }

  function exportPng() {
    if (!cyRef.current) return;
    const png = cyRef.current.png({ full: true, scale: 2 });
    const a = document.createElement("a");
    a.href = png;
    a.download = "knowledge_graph.png";
    a.click();
  }

  function exportDependencyReport(id: string) {
    const n = nodeById.get(id);
    if (!n) return;
    const outs = edgesBySource.get(id) ?? [];
    const ins = edgesByTarget.get(id) ?? [];
    const lines = [
      `# Dependency report — ${n.name}`,
      "",
      `**Type:** ${n.type}  **Status:** ${n.implementation_status}  **Confidence:** ${n.confidence}`,
      "",
      `${n.description}`,
      "",
      "## Outgoing relationships",
      ...outs.map((e) => `- ${e.relationship} → ${nodeById.get(e.target)?.name ?? e.target} — ${e.description}`),
      "",
      "## Incoming relationships",
      ...ins.map((e) => `- ${nodeById.get(e.source)?.name ?? e.source} → ${e.relationship} — ${e.description}`),
      "",
      "## Evidence",
      ...(n.evidence.length ? n.evidence.map((ev) => `- ${ev}`) : n.source_files.map((f) => `- ${f}`)),
    ];
    download(`${id.replace(/\./g, "_")}_dependency_report.md`, lines.join("\n"));
  }

  function download(filename: string, content: string) {
    const blob = new Blob([content], { type: "text/plain" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    a.click();
  }

  if (error) return <div className="loading">Failed to load graph: {error}</div>;
  if (!graph) return <div className="loading">Loading knowledge graph…</div>;

  const selectedNode = selected?.kind === "node" ? nodeById.get(selected.id) : null;
  const selectedEdge = selected?.kind === "edge" ? graph.edges.find((e) => e.id === selected.id) : null;

  return (
    <div className="app">
      <header className="topbar">
        <div className="topbar-left">
          <span className="app-title">{graph.graph_name}</span>
          <span className="pill">v{graph.schema_version}</span>
          <span className="count">{shownNodeIds.size} nodes shown / {graph.nodes.length} total</span>
          <span className="count">{shownEdges.length} edges shown / {graph.edges.length} total</span>
        </div>
        <div className="topbar-right">
          <input
            className="search"
            placeholder="Search nodes, files, technologies…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <button onClick={resetView}>Reset view</button>
          <div className="dropdown">
            <button>Export ▾</button>
            <div className="dropdown-menu">
              <button onClick={exportFullJson}>Full graph (JSON)</button>
              <button onClick={exportFilteredJson}>Filtered subgraph (JSON)</button>
              <button onClick={exportPng}>Visualization (PNG)</button>
              {selectedNode && <button onClick={() => exportDependencyReport(selectedNode.id)}>Selected node report (MD)</button>}
            </div>
          </div>
        </div>
      </header>
      {search && (
        <div className="search-results">
          {searchResults.length === 0 && <div className="search-empty">No matches.</div>}
          {searchResults.map((r) => (
            <div key={r.node.id} className="search-result" onClick={() => { focusNode(r.node.id); setSearch(""); }}>
              <strong>{r.node.name}</strong> <span className="muted">({r.node.type})</span>
            </div>
          ))}
        </div>
      )}
      <div className="body">
        <aside className="sidebar-left">
          <h4>Views</h4>
          {Object.entries(VIEW_PRESETS).map(([key, preset]) => (
            <button
              key={key}
              className={activeView === key ? "nav-item active" : "nav-item"}
              onClick={() => { setActiveView(key); setVisibleIds(null); }}
            >
              {preset.label}
            </button>
          ))}
          <h4>Filter: Type</h4>
          <select value={typeFilter ?? ""} onChange={(e) => setTypeFilter(e.target.value || null)}>
            <option value="">All types</option>
            {allTypes.map((t) => (
              <option key={t} value={t}>{t}</option>
            ))}
          </select>
          <h4>Filter: Status</h4>
          <select value={statusFilter ?? ""} onChange={(e) => setStatusFilter(e.target.value || null)}>
            <option value="">All statuses</option>
            {allStatuses.map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
          <h4>Min confidence: {minConfidence.toFixed(2)}</h4>
          <input type="range" min={0} max={1} step={0.05} value={minConfidence} onChange={(e) => setMinConfidence(parseFloat(e.target.value))} />

          <h4>Path tracing</h4>
          <select value={pathStart} onChange={(e) => setPathStart(e.target.value)}>
            <option value="">Start node…</option>
            {graph.nodes.map((n) => <option key={n.id} value={n.id}>{n.name}</option>)}
          </select>
          <select value={pathEnd} onChange={(e) => setPathEnd(e.target.value)}>
            <option value="">End node…</option>
            {graph.nodes.map((n) => <option key={n.id} value={n.id}>{n.name}</option>)}
          </select>
          <button onClick={findPath} disabled={!pathStart || !pathEnd}>Trace path</button>
          {pathResult === null && pathStart && pathEnd && <p className="muted small">No path traced yet.</p>}
          {pathResult && pathResult.length === 0 && <p className="muted small">No supported path exists.</p>}
          {pathResult && pathResult.length > 0 && (
            <p className="small">{pathResult.map((id) => nodeById.get(id)?.name ?? id).join(" → ")}</p>
          )}
        </aside>

        <main className="canvas-wrap">
          <div ref={containerRef} className="canvas" />
        </main>

        <aside className="sidebar-right">
          {!selected && <p className="muted">Select a node or edge to inspect it.</p>}
          {selectedNode && (
            <div>
              <h3>{selectedNode.name}</h3>
              <p className={`status-pill status-${selectedNode.implementation_status}`}>{selectedNode.implementation_status}</p>
              <p className="muted">{selectedNode.type} · {selectedNode.category}</p>
              <p>{selectedNode.description}</p>
              {selectedNode.notes && <p className="muted small"><em>{selectedNode.notes}</em></p>}
              <h5>Source files</h5>
              <ul className="mono small">{selectedNode.source_files.map((f) => <li key={f}>{f}</li>)}</ul>
              {selectedNode.source_symbols.length > 0 && (
                <>
                  <h5>Symbols</h5>
                  <ul className="mono small">{selectedNode.source_symbols.map((s) => <li key={s}>{s}</li>)}</ul>
                </>
              )}
              {selectedNode.technologies.length > 0 && (
                <div className="chips">{selectedNode.technologies.map((t) => <span key={t} className="chip">{t}</span>)}</div>
              )}
              <h5>Confidence: {selectedNode.confidence}</h5>
              {selectedNode.evidence.length > 0 && (
                <>
                  <h5>Evidence</h5>
                  <ul className="mono small">{selectedNode.evidence.map((e, i) => <li key={i}>{e}</li>)}</ul>
                </>
              )}
              <div className="actions">
                <button onClick={() => expandNode(selectedNode.id)}>Expand neighbors</button>
                <button onClick={() => collapseNode(selectedNode.id)}>Collapse neighbors</button>
                <button onClick={() => highlightDirection(selectedNode.id, "in")}>Highlight incoming</button>
                <button onClick={() => highlightDirection(selectedNode.id, "out")}>Highlight outgoing</button>
                <button onClick={clearHighlight}>Clear highlight</button>
              </div>
              <h5>Outgoing relationships ({(edgesBySource.get(selectedNode.id) ?? []).length})</h5>
              <ul className="small">
                {(edgesBySource.get(selectedNode.id) ?? []).map((e) => (
                  <li key={e.id}>
                    <span className="rel">{e.relationship}</span> →{" "}
                    <a onClick={() => focusNode(e.target)}>{nodeById.get(e.target)?.name ?? e.target}</a>
                  </li>
                ))}
              </ul>
              <h5>Incoming relationships ({(edgesByTarget.get(selectedNode.id) ?? []).length})</h5>
              <ul className="small">
                {(edgesByTarget.get(selectedNode.id) ?? []).map((e) => (
                  <li key={e.id}>
                    <a onClick={() => focusNode(e.source)}>{nodeById.get(e.source)?.name ?? e.source}</a> →{" "}
                    <span className="rel">{e.relationship}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
          {selectedEdge && (
            <div>
              <h3>{selectedEdge.relationship}</h3>
              <p>
                <a onClick={() => focusNode(selectedEdge.source)}>{nodeById.get(selectedEdge.source)?.name}</a>
                {" → "}
                <a onClick={() => focusNode(selectedEdge.target)}>{nodeById.get(selectedEdge.target)?.name}</a>
              </p>
              <p className={`status-pill status-${selectedEdge.implementation_status}`}>{selectedEdge.implementation_status}</p>
              <p>{selectedEdge.description}</p>
              <h5>Confidence: {selectedEdge.confidence}</h5>
              {selectedEdge.evidence.length > 0 && (
                <>
                  <h5>Evidence</h5>
                  <ul className="mono small">{selectedEdge.evidence.map((e, i) => <li key={i}>{e}</li>)}</ul>
                </>
              )}
            </div>
          )}
        </aside>
      </div>
    </div>
  );
}
