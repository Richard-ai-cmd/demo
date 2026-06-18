import { Wand2 } from "lucide-react";
import { FormEvent, useState } from "react";
import { UploadedAsset, uploadAsset } from "../api/assets";
import { createGenerationTask, GenerationTask, retryGenerationTask } from "../api/generation";
import { TaskProgress } from "../components/TaskProgress";

export function CreatePage() {
  const [title, setTitle] = useState("");
  const [prompt, setPrompt] = useState("");
  const [tags, setTags] = useState("Action, Arcade");
  const [task, setTask] = useState<GenerationTask | null>(null);
  const [assets, setAssets] = useState<UploadedAsset[]>([]);
  const [error, setError] = useState("");

  async function onFileChange(files: FileList | null) {
    if (!files?.length) return;
    setError("");
    try {
      const uploaded = await Promise.all(Array.from(files).map((file) => uploadAsset(file)));
      setAssets((current) => [...current, ...uploaded]);
    } catch {
      setError("Asset upload failed.");
    }
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (!prompt.trim()) {
      setError("Prompt is required.");
      return;
    }
    setError("");
    const result = await createGenerationTask({
      title: title || undefined,
      prompt,
      tags: tags.split(",").map((tag) => tag.trim()).filter(Boolean),
      asset_ids: assets.map((asset) => asset.id)
    });
    setTask(result);
  }

  async function onRetry(taskId: string) {
    setError("");
    try {
      setTask(await retryGenerationTask(taskId));
    } catch {
      setError("Retry failed.");
    }
  }

  return (
    <main className="page create-page">
      <section className="create-copy">
        <p className="eyebrow">Template Agent</p>
        <h1>Turn a game idea into a playable bundle.</h1>
        <p>For MVP delivery, the Agent chooses a stable template, writes bundle files, records metadata, and publishes the result to Home.</p>
      </section>
      <form className="create-form" onSubmit={onSubmit}>
        <label>Title<input aria-label="Title" value={title} onChange={(event) => setTitle(event.target.value)} placeholder="Meteor Dodge" /></label>
        <label>Prompt<textarea aria-label="Prompt" value={prompt} onChange={(event) => setPrompt(event.target.value)} placeholder="生成一个躲避陨石的小游戏..." /></label>
        <label>Tags<input aria-label="Tags" value={tags} onChange={(event) => setTags(event.target.value)} /></label>
        <label>Assets<input aria-label="Assets" type="file" multiple accept="image/*,video/*,.txt,.json" onChange={(event) => onFileChange(event.target.files)} /></label>
        {assets.length > 0 && (
          <ul className="asset-list">
            {assets.map((asset) => <li key={asset.id}><a href={asset.file_url} target="_blank" rel="noreferrer">{asset.file_name}</a></li>)}
          </ul>
        )}
        {error && <p role="alert" className="error-text">{error}</p>}
        <button className="primary-button" type="submit"><Wand2 size={16} />Generate</button>
      </form>
      {task && <TaskProgress task={task} onRetry={onRetry} />}
    </main>
  );
}
