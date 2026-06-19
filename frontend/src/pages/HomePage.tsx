import { Search } from "lucide-react";
import { useEffect, useState } from "react";
import { getErrorMessage } from "../api/errors";
import { GameListItem, listGames, listTags, toggleFavorite } from "../api/games";
import { GameCard } from "../components/GameCard";

export function HomePage() {
  const [games, setGames] = useState<GameListItem[]>([]);
  const [q, setQ] = useState("");
  const [tag, setTag] = useState("");
  const [tags, setTags] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [actionError, setActionError] = useState("");

  useEffect(() => {
    listTags()
      .then((result) => setTags(result.items))
      .catch(() => setTags([]));
  }, []);

  useEffect(() => {
    setLoading(true);
    setError("");
    listGames({ q, tag })
      .then((result) => setGames(result.items))
      .catch((error) => {
        setGames([]);
        setError(getErrorMessage(error, "Failed to load games."));
      })
      .finally(() => setLoading(false));
  }, [q, tag]);

  async function onFavorite(game: GameListItem) {
    setActionError("");
    try {
      const result = await toggleFavorite(game.id);
      setGames((current) => current.map((item) => {
        if (item.id !== game.id) return item;
        const delta = result.favorited === item.favorited ? 0 : result.favorited ? 1 : -1;
        return {
          ...item,
          favorited: result.favorited,
          favorite_count: Math.max(0, item.favorite_count + delta)
        };
      }));
    } catch (error) {
      setActionError(getErrorMessage(error, "Log in to save games."));
    }
  }

  return (
    <main className="page home-page">
      <section className="hero-band">
        <div>
          <p className="eyebrow">AI game publishing lab</p>
          <h1>Browse, generate, and launch tiny web games.</h1>
          <p className="hero-copy">GameWeb keeps the full MVP loop visible: published catalog, generated bundles, playable iframe assets, and task records.</p>
        </div>
        <div className="hero-meter">
          <span>{games.length}</span>
          <p>published games</p>
        </div>
      </section>

      <section className="toolbar">
        <label className="search-box">
          <Search size={18} />
          <input aria-label="Search games" value={q} onChange={(event) => setQ(event.target.value)} placeholder="Search games" />
        </label>
        <div className="filter-row">
          <button className={!tag ? "filter-active" : ""} onClick={() => setTag("")}>All</button>
          {tags.map((name) => <button className={tag === name ? "filter-active" : ""} key={name} onClick={() => setTag(name)}>{name}</button>)}
        </div>
      </section>

      {error && <p role="alert" className="error-banner">{error}</p>}
      {actionError && <p role="alert" className="error-banner">{actionError}</p>}
      {loading ? <p className="muted">Loading games...</p> : <section className="game-grid">{games.map((game) => <GameCard key={game.id} game={game} onFavorite={onFavorite} />)}</section>}
      {!loading && !error && games.length === 0 && <p className="empty-state">No games match this filter.</p>}
    </main>
  );
}
