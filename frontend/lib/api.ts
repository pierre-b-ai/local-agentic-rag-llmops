// FR : Appels relatifs via le proxy local ; propage les erreurs HTTP lisibles.
// EN : Relative calls through the local proxy; propagates readable HTTP errors.
import type { CollectionsResponse, ModelsResponse, RagRequest, RagResponse } from "../types/rag";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`/api/${path}`, { ...options, cache: "no-store" });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(typeof body?.detail === "string" ? body.detail : `Request failed (${response.status}).`);
  }
  return response.json() as Promise<T>;
}

export const getCollections = () => request<CollectionsResponse>("collections");
export const getModels = () => request<ModelsResponse>("models");
export const queryRag = (data: RagRequest) => request<RagResponse>("query", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(data),
});
