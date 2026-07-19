export default function SearchBar({ query, setQuery, typeDoc, setTypeDoc, onSearch, loading }) {
  const handleSubmit = (e) => {
    e.preventDefault();
    onSearch();
  };

  return (
    <form onSubmit={handleSubmit} className="search-bar">
      <input
        type="text"
        placeholder="Rechercher... (ex: زلزال, intelligence...)"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
      />
      <select value={typeDoc} onChange={(e) => setTypeDoc(e.target.value)}>
        <option value="">Tous les types</option>
        <option value="document">Documents</option>
        <option value="audio">Audio</option>
      </select>
      <button type="submit" disabled={loading}>
        {loading ? "Recherche..." : "Rechercher"}
      </button>
    </form>
  );
}