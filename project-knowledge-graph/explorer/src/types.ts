export interface GraphNode {
  id: string;
  name: string;
  type: string;
  category: string;
  description: string;
  implementation_status: string;
  source_files: string[];
  source_symbols: string[];
  technologies: string[];
  tags: string[];
  confidence: number;
  evidence: string[];
  notes: string;
}

export interface GraphEdge {
  id: string;
  source: string;
  target: string;
  relationship: string;
  description: string;
  evidence: string[];
  confidence: number;
  implementation_status: string;
}

export interface GraphData {
  schema_version: string;
  graph_name: string;
  generated_from: string;
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export const CATEGORY_COLORS: Record<string, string> = {
  project: "#1f2937",
  architecture: "#2563eb",
  data: "#d97706",
  ai: "#7c3aed",
  infrastructure: "#475569",
  engineering_knowledge: "#b45309",
};

export const STATUS_BORDER: Record<string, { style: string; color: string }> = {
  IMPLEMENTED: { style: "solid", color: "#16a34a" },
  PARTIALLY_IMPLEMENTED: { style: "dashed", color: "#d97706" },
  PLANNED: { style: "dotted", color: "#6b7280" },
  UNTESTED: { style: "dashed", color: "#ea580c" },
  LEGACY: { style: "solid", color: "#9ca3af" },
  DEPRECATED: { style: "solid", color: "#9ca3af" },
  UNVERIFIED: { style: "dashed", color: "#dc2626" },
};

export const VIEW_PRESETS: Record<string, { label: string; types?: string[]; categories?: string[] }> = {
  all: { label: "All nodes" },
  system_map: { label: "Complete System Map", types: ["Project", "SubProject", "Subsystem", "Database", "ExternalAPI"] },
  architecture: { label: "Architecture View", categories: ["architecture"], types: ["Database"] },
  data_flow: { label: "Execution / Data Flow View", types: ["Service", "Controller", "DataModel", "Database", "Prompt"] },
  ai_ml: { label: "AI / ML View", categories: ["ai"] },
  data_architecture: { label: "Data Architecture View", categories: ["data"] },
  security: { label: "Security View", types: ["SecurityControl", "FailureScenario", "Limitation", "Middleware"], categories: ["engineering_knowledge"] },
  tech_dependency: { label: "Technology Dependency View", types: ["Technology", "DesignDecision", "TradeOff"] },
  engineering_risk: { label: "Engineering Risk View", types: ["TechnicalDebt", "Limitation", "FailureScenario", "Requirement"] },
  interview: { label: "Interview Preparation View", types: ["InterviewTopic"] },
};
