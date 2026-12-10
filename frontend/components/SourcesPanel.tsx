// FR : Sources récupérées ; pages stockées à partir de zéro, affichées à partir de un.
// EN : Retrieved sources; stored zero-based pages are displayed one-based.
import type { Source, RetrievalMode } from "../types/rag";
export default function SourcesPanel({ sources, mode }: { sources: Source[]; mode: RetrievalMode }) {
  return <section className="sources" aria-labelledby="sources-title">
    <h2 id="sources-title">Context sources ({sources.length})</h2>
    <p className="muted">Passages supplied to generation, not necessarily cited by the model. Scores: {mode === "hybrid" ? "RRF" : mode === "bm25" ? "BM25" : "cosine similarity"} (not confidence probabilities).</p>
    {sources.map(source => {
      const metadata = source.payload?.metadata;
      const name = metadata?.source?.split(/[\\/]/).pop() || "Unknown source";
      return <details key={source.id} className="source">
        <summary><span className="reference">[{source.reference}]</span><span className="filename">{name}{metadata?.page != null && ` · Page ${metadata.page + 1}`}</span><span className="score">{source.score.toFixed(4)}</span></summary>
        <p className="source-text">{source.payload?.page_content}</p>
      </details>;
    })}
  </section>;
}
