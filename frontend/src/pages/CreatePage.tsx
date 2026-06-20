import { Play, Radio, RefreshCcw, Trash2, Wand2 } from "lucide-react";
import { FormEvent, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { UploadedAsset, uploadAsset } from "../api/assets";
import { getErrorMessage } from "../api/errors";
import { createGenerationTask, deleteGenerationTask, GenerationTask, getGenerationTask, listGenerationTasks, retryGenerationTask } from "../api/generation";
import { deleteGame, GameListItem, listMyGames, publishGame, unpublishGame } from "../api/games";
import { TaskProgress } from "../components/TaskProgress";

export function CreatePage() {
  const [title, setTitle] = useState("");
  const [prompt, setPrompt] = useState("");
  const [tags, setTags] = useState("Action, Arcade");
  const [task, setTask] = useState<GenerationTask | null>(null);
  const [history, setHistory] = useState<GenerationTask[]>([]);
  const [historyError, setHistoryError] = useState("");
  const [myGames, setMyGames] = useState<GameListItem[]>([]);
  const [myGamesError, setMyGamesError] = useState("");
  const [publishCovers, setPublishCovers] = useState<Record<string, File | null>>({});
  const [assets, setAssets] = useState<UploadedAsset[]>([]);
  const [assetUploadCount, setAssetUploadCount] = useState(0);
  const [error, setError] = useState("");
  const isUploadingAssets = assetUploadCount > 0;
  const formRef = useRef<HTMLFormElement | null>(null);
  const taskProgressRef = useRef<HTMLDivElement | null>(null);
  const shouldScrollToTaskProgress = useRef(false);

  function scrollToElement(element: HTMLElement | null) {
    window.requestAnimationFrame(() => {
      if (typeof element?.scrollIntoView === "function") {
        element.scrollIntoView({ behavior: "smooth", block: "start" });
      }
    });
  }

  useEffect(() => {
    let active = true;
    listGenerationTasks().then((response) => {
        if (active) {
          setHistory(Array.isArray(response.items) ? response.items : []);
        }
      })
      .catch((error) => {
        if (active) {
          setHistoryError(getErrorMessage(error, "Task history unavailable."));
        }
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    let active = true;
    listMyGames()
      .then((response) => {
        if (active) {
          setMyGames(Array.isArray(response.items) ? response.items : []);
        }
      })
      .catch((error) => {
        if (active) {
          setMyGamesError(getErrorMessage(error, "Published games unavailable."));
        }
      });
    return () => {
      active = false;
    };
  }, []);

  function rememberTask(nextTask: GenerationTask, replaceTaskId?: string) {
    setTask(nextTask);
    setHistory((current) => [
      nextTask,
      ...(Array.isArray(current) ? current : []).filter((item) => item.id !== nextTask.id && item.id !== replaceTaskId)
    ]);
  }

  function refreshMyGames() {
    return listMyGames()
      .then((response) => setMyGames(Array.isArray(response.items) ? response.items : []))
      .catch(() => undefined);
  }

  function loadGameForRegeneration(gameItem: GameListItem) {
    setTitle(gameItem.title);
    setPrompt(gameItem.source_prompt || gameItem.description);
    setTags(gameItem.tags.join(", "));
    setError("");
    scrollToElement(formRef.current);
  }

  function openHistoryTask(nextTask: GenerationTask) {
    shouldScrollToTaskProgress.current = true;
    setTask(nextTask);
  }

  useEffect(() => {
    if (!task || !shouldScrollToTaskProgress.current || !taskProgressRef.current) return;
    shouldScrollToTaskProgress.current = false;
    scrollToElement(taskProgressRef.current);
  }, [task]);

  useEffect(() => {
    if (!task || task.id.startsWith("local-") || !["pending", "running"].includes(task.status)) return;
    let active = true;
    const timer = window.setInterval(() => {
      getGenerationTask(task.id)
        .then((nextTask) => {
          if (!active) return;
          rememberTask(nextTask);
          if (nextTask.status === "succeeded" || nextTask.status === "failed") {
            window.clearInterval(timer);
            if (nextTask.result_game_id) {
              refreshMyGames();
            }
          }
        })
        .catch((error) => {
          if (active) {
            setError(getErrorMessage(error, "Task refresh failed."));
          }
        });
    }, 1000);
    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, [task?.id, task?.status]);

  async function onFileChange(files: FileList | null) {
    if (!files?.length) return;
    setError("");
    setAssetUploadCount((count) => count + files.length);
    try {
      const uploaded = await Promise.all(Array.from(files).map((file) => uploadAsset(file)));
      setAssets((current) => [...current, ...uploaded]);
    } catch (error) {
      setError(getErrorMessage(error, "Asset upload failed."));
    } finally {
      setAssetUploadCount((count) => Math.max(0, count - files.length));
    }
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (!title.trim()) {
      setError("Title is required.");
      return;
    }
    if (!prompt.trim()) {
      setError("Prompt is required.");
      return;
    }
    if (isUploadingAssets) {
      setError("Asset upload is still in progress.");
      return;
    }
    setError("");
    const temporaryTask: GenerationTask = {
      id: `local-${Date.now()}`,
      prompt,
      status: "running",
      status_message: "Request sent",
      progress: 10,
      logs: JSON.stringify(["Task queued", "Request sent"]),
      result_game_id: null,
      publication_status: null,
      error_message: null,
      artifact_manifest: { schema_version: "gameweb.bundle.v1" }
    };
    rememberTask(temporaryTask);
    try {
      const result = await createGenerationTask({
        title: title.trim(),
        prompt,
        tags: tags.split(",").map((tag) => tag.trim()).filter(Boolean),
        asset_ids: assets.map((asset) => asset.id)
      });
      rememberTask(result, temporaryTask.id);
      refreshMyGames();
    } catch (error) {
      setTask((current) => current?.id === temporaryTask.id ? null : current);
      setHistory((current) => current.filter((item) => item.id !== temporaryTask.id));
      setError(getErrorMessage(error, "Generation failed."));
    }
  }

  async function onRetry(taskId: string) {
    setError("");
    try {
      rememberTask(await retryGenerationTask(taskId));
    } catch (error) {
      setError(getErrorMessage(error, "Retry failed."));
    }
  }

  async function onDeleteTask(taskId: string) {
    setHistoryError("");
    const deletedTask = history.find((item) => item.id === taskId);
    try {
      await deleteGenerationTask(taskId);
      setHistory((current) => current.filter((item) => item.id !== taskId));
      if (deletedTask?.result_game_id) {
        setMyGames((current) => current.filter((item) => item.id !== deletedTask.result_game_id));
      }
      setTask((current) => current?.id === taskId ? null : current);
    } catch (error) {
      setHistoryError(getErrorMessage(error, "Delete task failed."));
    }
  }

  async function onToggleGamePublication(gameItem: GameListItem) {
    setMyGamesError("");
    try {
      const game = gameItem.status === "published"
        ? await unpublishGame(gameItem.id)
        : await publishGame(gameItem.id, publishCovers[gameItem.id]);
      const nextStatus = game.status;
      setMyGames((current) => current.map((item) => (
        item.id === gameItem.id ? { ...item, cover_url: game.cover_url, status: nextStatus, published_at: game.published_at } : item
      )));
      setPublishCovers((current) => ({ ...current, [gameItem.id]: null }));
      setHistory((current) => current.map((historyItem) => (
        historyItem.result_game_id === gameItem.id ? { ...historyItem, publication_status: nextStatus } : historyItem
      )));
      setTask((current) => current?.result_game_id === gameItem.id ? { ...current, publication_status: nextStatus } : current);
    } catch (error) {
      setMyGamesError(getErrorMessage(error, "Publication update failed."));
    }
  }

  async function onDeleteGame(gameItem: GameListItem) {
    setMyGamesError("");
    try {
      await deleteGame(gameItem.id);
      setMyGames((current) => current.filter((item) => item.id !== gameItem.id));
      setHistory((current) => current.map((historyItem) => (
        historyItem.result_game_id === gameItem.id ? { ...historyItem, publication_status: null } : historyItem
      )));
      setTask((current) => current?.result_game_id === gameItem.id ? { ...current, publication_status: null } : current);
    } catch (error) {
      setMyGamesError(getErrorMessage(error, "Delete game failed."));
    }
  }

  return (
    <main className="page create-page">
      <section className="create-copy">
        <p className="eyebrow">Template Agent</p>
        <h1>Turn a game idea into a playable bundle.</h1>
        <p>For MVP delivery, the Agent chooses a stable template, writes bundle files, records metadata, and saves the result as a draft for manual publishing.</p>
      </section>
      <form ref={formRef} className="create-form" onSubmit={onSubmit}>
        <label>Title<input aria-label="Title" value={title} onChange={(event) => setTitle(event.target.value)} placeholder="Meteor Dodge" /></label>
        <label>Prompt<textarea aria-label="Prompt" value={prompt} onChange={(event) => setPrompt(event.target.value)} placeholder="生成一个躲避陨石的小游戏..." /></label>
        <label>Tags<input aria-label="Tags" value={tags} onChange={(event) => setTags(event.target.value)} /></label>
        <label>Assets<input aria-label="Assets" type="file" multiple accept="image/*,video/*,.txt,.json" onChange={(event) => onFileChange(event.target.files)} /></label>
        {assets.length > 0 && (
          <ul className="asset-list">
            {assets.map((asset) => <li key={asset.id}><a href={asset.file_url} target="_blank" rel="noreferrer">{asset.file_name}</a></li>)}
          </ul>
        )}
        {isUploadingAssets && <p className="muted">Uploading assets...</p>}
        {error && <p role="alert" className="error-text">{error}</p>}
        <button className="primary-button" type="submit" disabled={isUploadingAssets}><Wand2 size={16} />Generate</button>
      </form>
      {task && (
        <div ref={taskProgressRef} className="task-progress-anchor">
          <TaskProgress task={task} onRetry={onRetry} />
        </div>
      )}
      <section className="history-panel game-management-panel" aria-label="Published games">
        <div className="history-heading">
          <div>
            <p className="eyebrow">Publication control</p>
            <h2>Published games</h2>
          </div>
          <span>{myGames.length}</span>
        </div>
        {myGamesError && <p role="alert" className="error-text">{myGamesError}</p>}
        {myGames.length === 0 && !myGamesError ? (
          <p className="muted">No generated games yet.</p>
        ) : (
          <ol className="history-list game-management-list">
            {myGames.map((gameItem) => (
              <li key={gameItem.id}>
                <div className="managed-game-item">
                  <img src={gameItem.cover_url} alt="" />
                  <div className="managed-game-copy">
                    <strong>{gameItem.title}</strong>
                    <span>{gameItem.description}</span>
                    <span className="history-meta">
                      <span>{gameItem.tags[0] ?? "Game"}</span>
                      <span>{gameItem.play_count} plays</span>
                      <span className={`publication-chip publication-${gameItem.status}`}>
                        {gameItem.status === "published" ? "Published" : "Draft"}
                      </span>
                    </span>
                    {gameItem.status !== "published" && (
                      <label className="cover-upload-control">
                        <span>{publishCovers[gameItem.id]?.name ?? "Cover image"}</span>
                        <input
                          aria-label={`Cover for ${gameItem.title}`}
                          type="file"
                          accept="image/png,image/jpeg,image/gif,image/svg+xml,image/webp"
                          onChange={(event) => {
                            const file = event.target.files?.[0] ?? null;
                            setPublishCovers((current) => ({ ...current, [gameItem.id]: file }));
                          }}
                        />
                      </label>
                    )}
                  </div>
                  <Link className="history-publish managed-game-play" to={`/play/${gameItem.id}`}>
                    <Play size={16} />
                    <span>Play</span>
                  </Link>
                  {gameItem.status !== "published" && (
                    <button
                      aria-label={`Regenerate ${gameItem.title}`}
                      className="history-publish"
                      type="button"
                      onClick={() => loadGameForRegeneration(gameItem)}
                    >
                      <RefreshCcw size={16} />
                      <span>Regenerate</span>
                    </button>
                  )}
                  <button
                    aria-label={`${gameItem.status === "published" ? "Unpublish" : "Publish"} ${gameItem.title}`}
                    className="history-publish"
                    type="button"
                    onClick={() => onToggleGamePublication(gameItem)}
                  >
                    <Radio size={16} />
                    <span>{gameItem.status === "published" ? "Unpublish" : "Publish"}</span>
                  </button>
                  <button
                    aria-label={`Delete ${gameItem.title}`}
                    className="history-delete managed-game-delete"
                    type="button"
                    onClick={() => onDeleteGame(gameItem)}
                  >
                    <Trash2 size={16} />
                  </button>
                </div>
              </li>
            ))}
          </ol>
        )}
      </section>
      <section className="history-panel" aria-label="Generation task history">
        <div className="history-heading">
          <div>
            <p className="eyebrow">Storage ledger</p>
            <h2>Task history</h2>
          </div>
          <span>{history.length}</span>
        </div>
        {historyError && <p role="alert" className="error-text">{historyError}</p>}
        {history.length === 0 && !historyError ? (
          <p className="muted">No generation tasks yet.</p>
        ) : (
          <ol className="history-list task-history-list">
            {history.map((item) => (
              <li key={item.id}>
                <div className="task-history-item">
                  <button
                    aria-label={`Open task ${item.prompt}`}
                    className="task-history-card"
                    type="button"
                    onClick={() => openHistoryTask(item)}
                  >
                    <span className="task-history-copy">
                      <span className="history-prompt">{item.prompt}</span>
                      <span className="task-history-detail">
                        {item.artifact_manifest?.agent?.template ?? item.artifact_manifest?.agent?.mode ?? "template-agent"}
                      </span>
                    </span>
                    <span className="history-meta">
                      <span className={`status-pill status-${item.status}`}>{item.status_message ?? item.status}</span>
                      <span>{item.artifact_manifest?.agent?.mode ?? "template-agent"}</span>
                      <span>{item.artifact_manifest?.storage?.provider ?? "local"}</span>
                      {item.result_game_id && (
                        <span className={`publication-chip publication-${item.publication_status ?? "draft"}`}>
                          {item.publication_status === "published" ? "Published" : "Draft"}
                        </span>
                      )}
                    </span>
                  </button>
                  <button
                    aria-label={`Delete ${item.prompt}`}
                    className="history-delete task-history-delete"
                    type="button"
                    onClick={() => onDeleteTask(item.id)}
                  >
                    <Trash2 size={16} />
                  </button>
                </div>
              </li>
            ))}
          </ol>
        )}
      </section>
    </main>
  );
}
