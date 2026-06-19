import { Heart, Play, Radio, Star } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getErrorMessage } from "../api/errors";
import { GameDetail, getGame, publishGame, toggleFavorite, toggleLike, unpublishGame } from "../api/games";

export function GameDetailPage() {
  const { id } = useParams();
  const [game, setGame] = useState<GameDetail | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!id) return;
    setError("");
    getGame(id)
      .then(setGame)
      .catch((error) => setError(getErrorMessage(error, "Failed to load game.")));
  }, [id]);

  async function onLike() {
    if (!id || !game) return;
    const result = await toggleLike(id);
    setGame({ ...game, liked: result.liked, like_count: game.like_count + (result.liked ? 1 : -1) });
  }

  async function onFavorite() {
    if (!id || !game) return;
    const result = await toggleFavorite(id);
    setGame({ ...game, favorited: result.favorited, favorite_count: game.favorite_count + (result.favorited ? 1 : -1) });
  }

  async function onTogglePublication() {
    if (!id || !game) return;
    setError("");
    try {
      setGame(game.status === "published" ? await unpublishGame(id) : await publishGame(id));
    } catch (error) {
      setError(getErrorMessage(error, "Failed to update publication status."));
    }
  }

  if (error) return <main className="page"><p role="alert" className="error-banner">{error}</p></main>;
  if (!game) return <main className="page"><p className="muted">Loading game...</p></main>;

  return (
    <main className="page detail-page">
      <img className="detail-cover" src={game.cover_url} alt="" />
      <section className="detail-copy">
        <p className="eyebrow">{game.tags.join(" / ")}</p>
        <h1>{game.title}</h1>
        <p>{game.description}</p>
        <p className="muted">By {game.author_name} · {game.play_count} plays</p>
        {game.is_owner && (
          <div className="owner-tools" aria-label="Owner publication tools">
            <span className={`status-pill status-${game.status}`}>Status: {game.status}</span>
            <button type="button" onClick={onTogglePublication}>
              <Radio size={16} />{game.status === "published" ? "Unpublish" : "Publish"}
            </button>
          </div>
        )}
        <div className="detail-stats">
          <button onClick={onLike}><Star size={16} />{game.liked ? "Liked" : "Like"} {game.like_count}</button>
          <button onClick={onFavorite}><Heart size={16} />{game.favorited ? "Saved" : "Save"} {game.favorite_count}</button>
        </div>
        {game.status === "published" && (
          <Link className="primary-button" to={`/play/${game.id}`}><Play size={16} />Play</Link>
        )}
      </section>
    </main>
  );
}
