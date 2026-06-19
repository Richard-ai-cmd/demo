import { BookmarkCheck } from "lucide-react";
import { useEffect, useState } from "react";
import { getErrorMessage } from "../api/errors";
import { GameListItem, listFavoriteGames, toggleFavorite } from "../api/games";
import { GameCard } from "../components/GameCard";

export function SavedPage() {
  const [games, setGames] = useState<GameListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [actionError, setActionError] = useState("");

  useEffect(() => {
    setLoading(true);
    setError("");
    listFavoriteGames()
      .then((result) => setGames(result.items))
      .catch((error) => {
        setGames([]);
        setError(getErrorMessage(error, "Failed to load saved games."));
      })
      .finally(() => setLoading(false));
  }, []);

  async function onFavorite(game: GameListItem) {
    setActionError("");
    try {
      const result = await toggleFavorite(game.id);
      if (!result.favorited) {
        setGames((current) => current.filter((item) => item.id !== game.id));
        return;
      }
      setGames((current) => current.map((item) => (
        item.id === game.id ? { ...item, favorited: true } : item
      )));
    } catch (error) {
      setActionError(getErrorMessage(error, "Failed to update saved games."));
    }
  }

  return (
    <main className="page saved-page">
      <section className="hero-band saved-hero">
        <div>
          <p className="eyebrow">Saved library</p>
          <h1>Your saved games.</h1>
          <p className="hero-copy">Keep track of published games you want to revisit, compare, or play again later.</p>
        </div>
        <div className="hero-meter">
          <BookmarkCheck size={26} />
          <span>{games.length}</span>
          <p>saved games</p>
        </div>
      </section>

      {error && <p role="alert" className="error-banner">{error}</p>}
      {actionError && <p role="alert" className="error-banner">{actionError}</p>}
      {loading ? (
        <p className="muted">Loading saved games...</p>
      ) : (
        <section className="game-grid">
          {games.map((game) => <GameCard key={game.id} game={game} onFavorite={onFavorite} />)}
        </section>
      )}
      {!loading && !error && games.length === 0 && <p className="empty-state">No saved games yet.</p>}
    </main>
  );
}
