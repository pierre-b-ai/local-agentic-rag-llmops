// FR : Contrats JSON partagés avec FastAPI ; scores de recherche, pas des probabilités.
// EN : JSON contracts shared with FastAPI; retrieval scores, not probabilities.
export type Source = {
  reference: number;
  id: string;
  score: number;
  payload: {
    page_content: string;
    metadata: { source: string; page: number | null };
  };
};

export type RetrievalMode = "dense" | "bm25" | "hybrid";
export type Workflow = "baseline" | "agentic";
export type RagRequest = { question: string; collection_name: string; model: string; mode: RetrievalMode; workflow: Workflow };
export type RagResponse = { answer: string; sources: Source[]; retrieval_mode: RetrievalMode; workflow: Workflow; status: string; steps: string[]; rewrites?: number; search_query?: string };
export type CollectionsResponse = { collections: string[] };
export type ModelsResponse = { models: string[]; default: string };
