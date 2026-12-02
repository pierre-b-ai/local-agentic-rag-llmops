// FR : Affiche la réponse et la durée totale, pas uniquement celle du modèle.
// EN : Displays the answer and total duration, not only model time.
type Props = { answer: string; model: string; elapsedMs: number; sourceCount: number };
export default function AnswerPanel({ answer, model, elapsedMs, sourceCount }: Props) {
  return <section className="panel" aria-labelledby="answer-title">
    <h2 id="answer-title">Answer</h2>
    <div className="metrics"><span>{model}</span><span>{(elapsedMs / 1000).toFixed(2)} s · total request</span><span>{sourceCount} retrieved chunks</span></div>
    <div className="answer-text">{answer || "The model returned an empty answer."}</div>
  </section>;
}
