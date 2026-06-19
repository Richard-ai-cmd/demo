import { ArrowLeft, Cloud, RotateCcw } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getErrorMessage } from "../api/errors";
import { GameDetail, getGame, recordPlay } from "../api/games";

export function PlayPage() {
  const { id } = useParams();
  const [game, setGame] = useState<GameDetail | null>(null);
  const [loadError, setLoadError] = useState("");
  const [frameKey, setFrameKey] = useState(0);
  const [frameError, setFrameError] = useState("");
  const frameRef = useRef<HTMLIFrameElement | null>(null);

  useEffect(() => {
    if (!id) return;
    setLoadError("");
    getGame(id)
      .then(setGame)
      .catch((error) => setLoadError(getErrorMessage(error, "Failed to load game.")));
    recordPlay(id).catch(() => undefined);
  }, [id]);

  useEffect(() => {
    const frame = frameRef.current;
    if (!frame) return;
    const onFrameError = () => setFrameError("Game failed to load.");
    frame.addEventListener("error", onFrameError);
    return () => frame.removeEventListener("error", onFrameError);
  }, [frameKey, game]);

  if (loadError) return <main className="page"><p role="alert" className="error-banner">{loadError}</p></main>;
  if (!game) return <main className="page"><p className="muted">Loading game...</p></main>;

  return (
    <main className="play-page">
      <div className="play-bar">
        <Link to={`/games/${game.id}`}><ArrowLeft size={16} />Detail</Link>
        <strong>{game.title}</strong>
        <div className="play-actions">
          <a className="artifact-link" href={game.manifest_url} target="_blank" rel="noreferrer">
            <Cloud size={15} />Remote artifact
          </a>
          <span>{game.tags.join(", ")}</span>
          <button type="button" onClick={() => {
            setFrameError("");
            setFrameKey((current) => current + 1);
          }}>
            <RotateCcw size={15} />Restart
          </button>
        </div>
      </div>
      {frameError && <p role="alert" className="frame-error">{frameError}</p>}
      <iframe
        ref={frameRef}
        key={frameKey}
        title={game.title}
        className="game-frame"
        src={game.play_url}
        sandbox="allow-scripts allow-same-origin"
        onError={() => setFrameError("Game failed to load.")}
      />
    </main>
  );
}
