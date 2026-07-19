import { useState, useEffect } from "react";
import axios from "axios";
import SearchBar from "./components/SearchBar";
import ResultCard from "./components/ResultCard";
import LogoSnrt from "./assets/LogoSnrt.jpg";
import "./App.css";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8080";

function App() {
  const [query, setQuery] = useState("");
  const [typeDoc, setTypeDoc] = useState("");
  const [results, setResults] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [stats, setStats] = useState(null);

  useEffect(() => {
    axios.get(`${API_URL}/stats`)
      .then((res) => setStats(res.data))
      .catch(() => {});
  }, []);

  const handleSearch = async () => {
    if (!query.trim()) return;
    setLoading(true);
    setError(null);

    try {
      const res = await axios.get(`${API_URL}/search`, {
        params: { q: query, type_doc: typeDoc || undefined, rows: 20 },
      });
      setResults(res.data.results || []);
      setTotal(res.data.total || 0);
    } catch (err) {
      setError("Erreur lors de la recherche. Vérifie que l'API tourne.");
      setResults([]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app">
      <div className="hero">
        <img src={LogoSnrt} className="logo-mark" alt="SNRT" />

        <h1>SNRT Search</h1>
        <div className="hero-underline" />

        {stats && (
          <p className="stats-line">
            {stats.total} documents indexés — {stats.documents} textes, {stats.audio} audio
          </p>
        )}

        <SearchBar
          query={query}
          setQuery={setQuery}
          typeDoc={typeDoc}
          setTypeDoc={setTypeDoc}
          onSearch={handleSearch}
          loading={loading}
        />

        {loading && <div className="loading-bar" />}
      </div>

      {error && <p className="error">{error}</p>}

      {!loading && results.length > 0 && (
        <p className="results-count">{total} résultat(s) trouvé(s)</p>
      )}

      <div className="results-list">
        {results.map((doc) => (
          <ResultCard key={doc.id} doc={doc} />
        ))}
      </div>

      {!loading && query && results.length === 0 && !error && (
        <p className="no-results">Aucun résultat pour « {query} »</p>
      )}
    </div>
  );
}

export default App;