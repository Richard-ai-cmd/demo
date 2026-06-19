import { Heart, Play, Tags, UserRound } from "lucide-react";
import { Link } from "react-router-dom";
import type { GameListItem } from "../api/games";

function formatPublishedAt(value: string | null) {
  if (!value) return "Published date unavailable";
  return `Published ${new Date(value).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" })}`;
}

export function GameCard({ game, onFavorite }: { game: GameListItem; onFavorite?: (game: GameListItem) => void }) {
  const favoriteLabel = `${game.favorited ? "Saved" : "Save"} ${game.title}`;
  return (
    <article className="game-card">
      <img className="game-cover" src={game.cover_url} alt="" />
      <div className="game-card-body">
        <div className="game-card-meta">
          <span><Tags size={14} />{game.tags[0] ?? "Game"}</span>
          <span>{game.play_count} plays</span>
        </div>
        <h2>{game.title}</h2>
        <p className="author-line"><UserRound size={14} />By {game.author_name}</p>
        <p className="game-description">{game.description}</p>
        <p className="published-line">{formatPublishedAt(game.published_at)}</p>
        <div className="tag-row">
          {game.tags.map((tag) => <span key={tag}>{tag}</span>)}
        </div>
        <div className="engagement-row">
          <span>{game.like_count} likes</span>
          <span>{game.favorite_count} saves</span>
        </div>
        <div className="card-actions">
          <Link to={`/games/${game.id}`}>Detail</Link>
          <button
            type="button"
            className={game.favorited ? "favorite-button favorite-active" : "favorite-button"}
            aria-label={favoriteLabel}
            onClick={() => onFavorite?.(game)}
          >
            <Heart size={15} />{game.favorited ? "Saved" : "Save"}
          </button>
          <Link className="play-link" to={`/play/${game.id}`}><Play size={15} />Play</Link>
        </div>
      </div>
    </article>
  );
}
