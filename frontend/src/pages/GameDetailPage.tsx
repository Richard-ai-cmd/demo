import { Heart, Play, Star } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { GameDetail, getGame, toggleFavorite, toggleLike } from "../api/games";

export function GameDetailPage() {
  const { id } = useParams();
  const [game, setGame] = useState<GameDetail | null>(null);

  useEffect(() => {
    if (id) getGame(id).then(setGame);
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

  if (!game) return <main className="page"><p className="muted">Loading game...</p></main>;

  return (
    <main className="page detail-page">
      <img className="detail-cover" src={game.cover_url} alt="" />
      <section className="detail-copy">
        <p className="eyebrow">{game.tags.join(" / ")}</p>
        <h1>{game.title}</h1>
        <p>{game.description}</p>
        <p className="muted">By {game.author_name} · {game.play_count} plays</p>
        <div className="detail-stats">
          <button onClick={onLike}><Star size={16} />{game.liked ? "Liked" : "Like"} {game.like_count}</button>
          <button onClick={onFavorite}><Heart size={16} />{game.favorited ? "Saved" : "Save"} {game.favorite_count}</button>
        </div>
        <Link className="primary-button" to={`/play/${game.id}`}><Play size={16} />Play</Link>
      </section>
    </main>
  );
}
