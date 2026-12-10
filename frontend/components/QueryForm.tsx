// FR : Formulaire contrôlé ; empêche les soumissions pendant une requête.
// EN : Controlled form; prevents submission during a request.
import type { FormEvent } from "react";
import type { RetrievalMode, Workflow, ThinkingMode } from "../types/rag";

type Props = {
  collections: string[]; models: string[]; collection: string; model: string;
  thinking: ThinkingMode; thinkingOptions: boolean[]; onThinkingChange: (value: ThinkingMode) => void;
  workflow: Workflow; onWorkflowChange: (value: Workflow) => void;
  mode: RetrievalMode; onModeChange: (value: RetrievalMode) => void;
  question: string; loading: boolean; initializing: boolean;
  onCollectionChange: (value: string) => void; onModelChange: (value: string) => void;
  onQuestionChange: (value: string) => void; onSubmit: () => void;
};

export default function QueryForm(p: Props) {
  const busy = p.loading || p.initializing;
  const disabled = busy || !p.collection || !p.model || !p.question.trim();
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!disabled) p.onSubmit();
  }
  return <form className="panel query-form" onSubmit={submit}>
    <h2>Ask your documents</h2>
    <div className="selectors">
      <label htmlFor="collection">Document collection
        <select id="collection" value={p.collection} onChange={e => p.onCollectionChange(e.target.value)} disabled={busy || !p.collections.length}>
          {!p.collections.length && <option value="">No collections available</option>}
          {p.collections.map(name => <option key={name}>{name}</option>)}
        </select>
      </label>
      <label htmlFor="model">LLM model
        <select id="model" value={p.model} onChange={e => p.onModelChange(e.target.value)} disabled={busy || !p.models.length}>
          {!p.models.length && <option value="">No models available</option>}
          {p.models.map(name => <option key={name}>{name}</option>)}
        </select>
      </label>
    </div>
    <label htmlFor="thinking">Thinking
      <select id="thinking" value={p.thinking} onChange={e => p.onThinkingChange(e.target.value as ThinkingMode)} disabled={busy || !p.thinkingOptions.length}>
        <option value="auto">Auto (model default)</option>
        {p.thinkingOptions.includes(true) && <option value="on">On</option>}
        {p.thinkingOptions.includes(false) && <option value="off">Off</option>}
      </select>
    </label>
    <label htmlFor="workflow">Workflow
      <select id="workflow" value={p.workflow} onChange={e => p.onWorkflowChange(e.target.value as Workflow)} disabled={busy}>
        <option value="agentic">Agentic (LangGraph)</option><option value="baseline">Baseline</option>
      </select>
    </label>
    <label htmlFor="mode">Retrieval mode
      <select id="mode" value={p.mode} onChange={e => p.onModeChange(e.target.value as RetrievalMode)} disabled={busy}>
        <option value="hybrid">Hybrid (RRF)</option><option value="dense">Dense (cosine)</option><option value="bm25">Lexical (BM25)</option>
      </select>
    </label>
    <label htmlFor="question">Question
      <textarea id="question" value={p.question} onChange={e => p.onQuestionChange(e.target.value)} disabled={busy} rows={4} placeholder="Ask a question about your documents…" />
    </label>
    <div className="actions"><button type="submit" disabled={disabled}>{p.initializing ? "Loading configuration…" : p.loading ? "Generating answer…" : "Ask question"}</button>
      {p.loading && <span className="muted" role="status">Retrieving documents and running local inference…</span>}
    </div>
  </form>;
}
