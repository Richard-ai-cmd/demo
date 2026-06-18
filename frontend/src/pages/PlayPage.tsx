import { ArrowLeft } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { GameDetail, getGame, recordPlay } from "../api/games";

export function PlayPage() {
  const { id } = useParams();
  const [game, setGame] = useState<GameDetail | null>(null);

  useEffect(() => {
    if (!id) return;
    getGame(id).then(setGame);
    recordPlay(id);
  }, [id]);

  if (!game) return <main className="page"><p className="muted">Loading game...</p></main>;

  return (
    <main className="play-page">
      <div className="play-bar">
        <Link to={`/games/${game.id}`}><ArrowLeft size={16} />Detail</Link>
        <strong>{game.title}</strong>
        <span>{game.tags.join(", ")}</span>
      </div>
      <iframe title={game.title} className="game-frame" src={game.play_url} sandbox="allow-scripts allow-same-origin" />
    </main>
  );
}
