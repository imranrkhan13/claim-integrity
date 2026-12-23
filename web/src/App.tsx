import { useEffect, useState } from 'react';
import Documents from './Documents';
import Scores from './Scores';
import type { Doc } from './lib/checker';
import './styles.css';

export default function App() {
  const [showScores, setShowScores] = useState(location.hash === '#scores');
  const [docs, setDocs] = useState<Doc[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch('data/corpus.json')
      .then((r) => r.json())
      .then((d: { documents: Doc[] }) => setDocs(d.documents))
      .catch(() => setError('The corpus could not be loaded.'));
  }, []);

  return (
    <div className="shell">
      <header className="top">
        <h1>Claim-integrity checker</h1>
        <button className="link" onClick={() => { setShowScores(!showScores); history.replaceState(null, '', showScores ? '#documents' : '#scores'); }}>
          {showScores ? 'Back to the documents' : 'Scores'}
        </button>
      </header>
      {error && <p className="warn">{error}</p>}
      {showScores ? <Scores /> : docs ? <Documents docs={docs} /> : <p className="muted">Loading…</p>}
    </div>
  );
}
