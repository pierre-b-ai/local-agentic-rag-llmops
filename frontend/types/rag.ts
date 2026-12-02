// FR : Contrats JSON partagés avec FastAPI ; scores cosinus, pas des probabilités.
// EN : JSON contracts shared with FastAPI; cosine scores, not probabilities.
export type Source = {
  reference: number;
  id: string;
  score: number;
  payload: {
    page_content: string;
    metadata: { source: string; page: number | null };
  };
};

export type RagRequest = { question: string; collection_name: string; model: string };
export type RagResponse = { answer: string; sources: Source[] };
export type CollectionsResponse = { collections: string[] };
export type ModelsResponse = { models: string[]; default: string };
