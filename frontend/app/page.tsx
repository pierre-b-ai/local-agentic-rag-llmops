"use client";

// FR : Coordonne les sélections et mesure le temps total côté navigateur.
// EN : Coordinates selections and measures total browser-side request time.


import { useEffect, useRef, useState } from "react";
import Header from "../components/Header";
import QueryForm from "../components/QueryForm";
import AnswerPanel from "../components/AnswerPanel";
import SourcesPanel from "../components/SourcesPanel";
import { getCollections, getModels, queryRag } from "../lib/api";
import type { RagResponse, RetrievalMode, Workflow } from "../types/rag";

type CompletedQuery = { response: RagResponse; model: string; elapsedMs: number };

export default function Home() {
  const [collections, setCollections] = useState<string[]>([]);
  const [models, setModels] = useState<string[]>([]);
  const [collection, setCollection] = useState("");
  const [model, setModel] = useState("");
  const [workflow, setWorkflow] = useState<Workflow>("agentic");
  const [mode, setMode] = useState<RetrievalMode>("hybrid");
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<CompletedQuery | null>(null);
  const [initializing, setInitializing] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const inFlight = useRef(false);

  useEffect(() => {
    let active = true;
    async function initialize() {
      try {
        const [c, m] = await Promise.all([getCollections(), getModels()]);
        if (!active) return;
        setCollections(c.collections);
        setCollection(c.collections.includes("industrial") ? "industrial" : c.collections[0] ?? "");
        setModels(m.models);
        setModel(m.models.includes(m.default) ? m.default : m.models[0] ?? "");
        if (!c.collections.length || !m.models.length) setError("No document collections or compatible local models available.");
      } catch (err) {
        if (active) setError(err instanceof Error ? err.message : "Unable to connect to the backend.");
      } finally {
        if (active) setInitializing(false);
      }
    }
    void initialize();
    return () => { active = false; };
  }, []);

  async function submitQuestion() {
    if (inFlight.current || !question.trim() || !collection || !model) return;
    inFlight.current = true;
    setLoading(true);
    setError("");
    setResult(null);
    const start = performance.now();
    const selectedModel = model;
    try {
      const response = await queryRag({ question: question.trim(), collection_name: collection, model: selectedModel, mode, workflow });
      setResult({ response, model: selectedModel, elapsedMs: performance.now() - start });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unexpected error.");
    } finally {
      inFlight.current = false;
      setLoading(false);
    }
  }

  return <main className="shell">
    <Header />
    <QueryForm collections={collections} models={models} collection={collection} model={model}
      workflow={workflow} onWorkflowChange={setWorkflow} mode={mode} onModeChange={setMode} question={question} loading={loading} initializing={initializing}
      onCollectionChange={setCollection} onModelChange={setModel} onQuestionChange={setQuestion} onSubmit={submitQuestion} />
    {error && <p className="error" role="alert">{error}</p>}
    {result && <>
      <AnswerPanel answer={result.response.answer} model={result.model} elapsedMs={result.elapsedMs} sourceCount={result.response.sources.length} />
      <p className="muted" role="status">Workflow: {result.response.steps.join(" → ")} · {result.response.status}</p>
      {result.response.rewrites ? <p className="muted">Rewritten search: {result.response.search_query}</p> : null}
      <SourcesPanel sources={result.response.sources} mode={result.response.retrieval_mode} />
    </>}
  </main>;
}
