import { useState, useEffect } from "react";
import axios from "axios";
import SearchBar from "./components/SearchBar";
import ResultCard from "./components/ResultCard";
import ChatBox from "./components/ChatBox";
import LogoSnrt from "./assets/LogoSnrt.jpg";
import "./App.css";
import { useAuth } from "./context/AuthContext";
import AuthForm from "./components/AuthForm";
import Historique from "./components/Historique";
import { apiAvecToken } from "./utils/api";
import Dashboard from "./components/Dashboard";
import DocumentsEditor from "./components/DocumentsEditor";
import Monitoring from "./components/Monitoring";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8080";

function App() {
  const [mode, setMode] = useState("search");
  const [query, setQuery] = useState("");
  const [typeDoc, setTypeDoc] = useState("");
  const [results, setResults] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [stats, setStats] = useState(null);
  const { user, token, logout, loadingAuth } = useAuth();
  
  useEffect(() => {
    if (!user) return; 
    axios.get(`${API_URL}/stats`)
      .then((res) => setStats(res.data))
      .catch(() => {});
  }, [user]);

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

      // Sauvegarde dans l'historique (silencieuse, ne bloque pas l'UI en cas d'échec)
    apiAvecToken(token).post("/historique", {
      type: "recherche",
      contenu: query,
      total_resultats: res.data.total || 0,
    }).catch(() => {});
    } catch (err) {
      setError("Erreur lors de la recherche. Vérifie que l'API tourne.");
      setResults([]);
    } finally {
      setLoading(false);
    }
  };

  
  if (loadingAuth) return null;

  if (!user) {
    return (
      <div className="app">
        <div className="hero">
          <img src={LogoSnrt} className="logo-mark" alt="SNRT" />
          <h1>SNRT Search</h1>
          <div className="hero-underline" />
          <AuthForm />
        </div>
      </div>
    );
  }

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

        <p className="stats-line">
          Connecté en tant que {user.email} — <button className="logout-link" onClick={logout}>Déconnexion</button>
        </p>

        <div className="mode-switch" role="tablist" aria-label="Mode">
          <button
            role="tab"
            aria-selected={mode === "search"}
            className={mode === "search" ? "mode-tab active" : "mode-tab"}
            onClick={() => setMode("search")}
          >
            Recherche
          </button>
          <button
            role="tab"
            aria-selected={mode === "chat"}
            className={mode === "chat" ? "mode-tab active" : "mode-tab"}
            onClick={() => setMode("chat")}
          >
            Chat
          </button>
          <button
          role="tab"
          aria-selected={mode === "historique"}
          className={mode === "historique" ? "mode-tab active" : "mode-tab"}
          onClick={() => setMode("historique")}
          >
           Historique
         </button>
         <button
         role="tab"
         aria-selected={mode === "dashboard"}
         className={mode === "dashboard" ? "mode-tab active" : "mode-tab"}
         onClick={() => setMode("dashboard")}
         >
         Dashboard
        </button>
        <button
        role="tab"
        aria-selected={mode === "documents"}
        className={mode === "documents" ? "mode-tab active" : "mode-tab"}
        onClick={() => setMode("documents")}
        >
        Documents
        </button>
        <button
        role="tab"
        aria-selected={mode === "monitoring"}
        className={mode === "monitoring" ? "mode-tab active" : "mode-tab"}
        onClick={() => setMode("monitoring")}
        >
        Monitoring
        </button>
        </div>

        {mode === "search" && (
          <>
            <SearchBar
              query={query}
              setQuery={setQuery}
              typeDoc={typeDoc}
              setTypeDoc={setTypeDoc}
              onSearch={handleSearch}
              loading={loading}
            />
            {loading && <div className="loading-bar" />}
          </>
        )}
      </div>

      {mode === "search" && (
        <>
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
        </>
      )}

      {mode === "chat" && <ChatBox />}

      {mode === "historique" && (
  <Historique
    onRejouer={(entry) => {
      if (entry.type === "recherche") {
        setQuery(entry.contenu);
        setMode("search");
        // on relance la recherche avec ce texte
        setTimeout(() => handleSearch(), 0);
      }
    }}
  />
)}
      {mode === "dashboard" && <Dashboard />}
      {mode === "documents" && <DocumentsEditor />}
      {mode === "monitoring" && <Monitoring />}
    </div>
  );
}

export default App;