# Graph Explorer — Interaction Spec

Describes the behavior of `explorer/` (React + TypeScript + Cytoscape.js), which renders
`data/project_graph.json`.

## Layout

- **Top bar**: project name, graph schema version, live total-nodes/total-edges counts (reflect the
  *currently filtered* subgraph, not always the full graph), a search box, "Reset view", and "Export".
- **Left sidebar**: a view/category picker generated from the real `category` and `type` fields in the
  loaded graph (never hardcoded) — All, Architecture, Backend/Frontend split (by node id prefix), AI/ML,
  Data, Infrastructure, Security, Engineering Decisions, Tests, Limitations — plus the 9 predefined
  perspectives (Phase 6).
- **Center canvas**: Cytoscape.js graph, `cose` layout by default (switchable to `breadthfirst` for
  dependency/path views).
- **Right sidebar**: Node/Edge inspector — populated on selection, empty-state ("Select a node or edge")
  otherwise.

## Navigation

- Pan: click-drag on empty canvas. Zoom: scroll wheel or pinch. Node drag: click-drag a node (layout does
  not fight the user's manual placement after a drag).
- **Fit to screen** / **Reset layout** buttons in the top bar.
- **Focus selected node**: centers and zooms to the selection, dims non-neighbors.
- **Expand neighbors** / **Collapse neighbors**: progressive disclosure — the initial render shows only
  `Project`/`SubProject`/`Subsystem` nodes plus one hop; expanding a node pulls in its direct neighbors.
- **Highlight incoming / outgoing / full path**: colors edges by direction relative to the selected node;
  path tracing (Feature 4) highlights every edge on a found path and nothing else.

## Search

Indexed client-side over `name`, `description`, `source_files`, `technologies`, `tags`, and
`id` at load time (a simple inverted index, rebuilt once per graph load — see Performance). A result click
focuses that node (expands if hidden, fits view, opens the inspector).

## Filters

Filter controls combine with logical AND: node type, category, implementation status, technology,
subsystem (by id prefix), confidence (slider, minimum threshold). Filtering never mutates
`window.__graphData` (the parsed JSON held in memory) — it only recomputes which elements are passed to
Cytoscape's `elements()` on the next render, so clearing all filters always restores the complete graph.

## Node / edge inspector

**Node selected** shows every field from the schema (`name`, `type`, `description`,
`implementation_status` as a colored pill, `source_files` as clickable-looking monospace paths,
`source_symbols`, `technologies` as tag chips, `confidence`, `evidence` list, `notes`), plus **computed**
sections: incoming relationships, outgoing relationships, dependents (reverse `DEPENDS_ON`/`CALLS`), and a
one-click list of directly linked `Test`, `DesignDecision`, `Limitation`, and `InterviewTopic` nodes.

**Edge selected** shows source/target names (both clickable to re-focus), relationship type, description,
evidence, confidence, implementation status.

## Dependency exploration (Feature 3)

A depth stepper (1/2/full) next to the inspector's "Dependencies"/"Dependents" sections re-runs a bounded
BFS over `DEPENDS_ON`/`CALLS`/`READS_FROM`/`WRITES_TO` edges from the selected node and re-renders just that
neighborhood.

## Path tracing (Feature 4)

Start/end node pickers (autocomplete over node names) run an unweighted BFS shortest-path over the full
edge set; if no path exists, the UI says so explicitly rather than showing an empty canvas. A found path is
rendered as an isolated subgraph with edges numbered in traversal order.

## Subgraph isolation (Feature 5)

"Isolate" on a node/category/technology swaps the rendered element set to that node's closure (or every
node tagged with that technology) plus one hop of context; "Show full graph" restores the complete,
unfiltered graph instantly (the full parsed graph is always kept in memory, never discarded).

## Views (Phase 6)

Nine buttons in the top bar switch between predefined starting subgraphs/layouts: Complete System Map,
Architecture View, Execution/Data Flow View, AI/ML View, Data Architecture View, Security View, Technology
Dependency View, Engineering Risk View, Interview Preparation View. Each view is a declared filter preset
(a list of node `type`s/`category`s to include plus a default layout), not a separately maintained dataset
— all nine read from the same `project_graph.json`.

## Export (Feature 8)

- **Full graph JSON**: re-serializes the in-memory parsed graph (always the untruncated original).
- **Filtered subgraph JSON**: serializes exactly the elements currently rendered.
- **Visualization PNG**: `cy.png({full: true})`.
- **Node dependency report (Markdown)**: generated client-side from the selected node's computed
  dependencies/dependents/tests/limitations sections.

## Performance (Phase 8)

- Elements are filtered **before** being handed to Cytoscape, never rendered-then-hidden.
- Layout (`cose`) only re-runs on an explicit "Reset layout"/view-switch action, not on every
  selection/filter change — selection and filtering restyle existing positions.
- Search uses a prebuilt index, not a per-keystroke full scan.
- Initial render shows the collapsed high-level view (≈15 nodes), not all 195+ at once, consistent with
  "Do not display every node with every relationship at once."
