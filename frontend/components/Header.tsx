// FR : Identité de la baseline V0 ; orchestration agentique prévue en V3.
// EN : V0 baseline identity; agent orchestration is planned for V3.
export default function Header() {
  return <header className="header">
    <div><p className="eyebrow">LOCAL DOCUMENT INTELLIGENCE</p><h1>Local Agentic RAG</h1><p className="muted">Dense retrieval · Local inference · Source-grounded answers</p></div>
    <span className="version">V0</span>
  </header>;
}
