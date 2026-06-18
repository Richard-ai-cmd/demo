import { Search } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { GameListItem, listGames } from "../api/games";
import { GameCard } from "../components/GameCard";

export function HomePage() {
  const [games, setGames] = useState<GameListItem[]>([]);
  const [q, setQ] = useState("");
  const [tag, setTag] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    listGames({ q, tag })
      .then((result) => setGames(result.items))
      .finally(() => setLoading(false));
  }, [q, tag]);

  const tags = useMemo(() => Array.from(new Set(games.flatMap((game) => game.tags))), [games]);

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

      {loading ? <p className="muted">Loading games...</p> : <section className="game-grid">{games.map((game) => <GameCard key={game.id} game={game} />)}</section>}
      {!loading && games.length === 0 && <p className="empty-state">No games match this filter.</p>}
    </main>
  );
}
