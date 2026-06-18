import { Play, Tags } from "lucide-react";
import { Link } from "react-router-dom";
import type { GameListItem } from "../api/games";

function formatPublishedAt(value: string | null) {
  if (!value) return "Published date unavailable";
  return `Published ${new Date(value).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" })}`;
}

export function GameCard({ game }: { game: GameListItem }) {
  return (
    <article className="game-card">
      <img className="game-cover" src={game.cover_url} alt="" />
      <div className="game-card-body">
        <div className="game-card-meta">
          <span><Tags size={14} />{game.tags[0] ?? "Game"}</span>
          <span>{game.play_count} plays</span>
        </div>
        <h2>{game.title}</h2>
        <p>{game.description}</p>
        <p className="published-line">{formatPublishedAt(game.published_at)}</p>
        <div className="tag-row">
          {game.tags.map((tag) => <span key={tag}>{tag}</span>)}
        </div>
        <div className="card-actions">
          <Link to={`/games/${game.id}`}>Detail</Link>
          <Link className="play-link" to={`/play/${game.id}`}><Play size={15} />Play</Link>
        </div>
      </div>
    </article>
  );
}
