import { CheckCircle2, ClipboardCheck, Database, ExternalLink, ShieldCheck } from "lucide-react";
import { Link } from "react-router-dom";
import type { GenerationLogEntry, GenerationTask } from "../api/generation";

function normalizeLogs(rawLogs: string): GenerationLogEntry[] {
  try {
    const parsed = JSON.parse(rawLogs);
    if (Array.isArray(parsed)) {
      return parsed.map((entry) => {
        if (typeof entry === "string") return entry;
        if (entry && typeof entry === "object") return entry as GenerationLogEntry;
        return String(entry);
      });
    }
  } catch {
    return [rawLogs];
  }
  return [rawLogs];
}

function logMessage(entry: GenerationLogEntry): string {
  return typeof entry === "string" ? entry : entry.message ?? entry.phase ?? "Agent step";
}

function isAgentLog(entry: GenerationLogEntry): entry is Exclude<GenerationLogEntry, string> {
  return typeof entry !== "string" && Boolean(entry.agent || entry.phase || entry.status);
}

export function TaskProgress({ task, onRetry }: { task: GenerationTask; onRetry?: (taskId: string) => void }) {
  const logs = normalizeLogs(task.logs);
  const agentLogs = logs.filter(isAgentLog);

  const manifest = task.artifact_manifest;
  const assets = manifest?.assets ?? [];
  const costTokens = manifest?.cost?.estimated_tokens;
  const versionNumber = manifest?.version?.number;
  const entryObject = manifest?.storage?.objects?.["index.html"];
  const repairAttempts = manifest?.agent?.repair_attempts;
  const maxRepairAttempts = manifest?.agent?.max_repair_attempts;
  const gdd = manifest?.gdd;
  const qa = manifest?.qa;
  const statusLabel = task.status_message || task.status;
  const visibleLogs = logs.slice(-5).map(logMessage);

  return (
    <section className="task-panel">
      <div className="task-header">
        <CheckCircle2 size={20} />
        <div>
          <h2>Generation task</h2>
          <p className="task-status-line">
            <span>{statusLabel}</span>
            <strong>{task.progress}%</strong>
          </p>
        </div>
      </div>
      <progress value={task.progress} max={100} />
      {manifest && (
        <div className="artifact-summary" aria-label="Artifact metadata">
          <div className="artifact-summary-title">
            <Database size={17} />
            <h3>Artifact manifest</h3>
          </div>
          <div className="artifact-grid">
            <span>Schema<strong>{manifest.schema_version ?? "unknown"}</strong></span>
            <span>Storage<strong>{manifest.storage?.provider ?? "unknown"}</strong></span>
            <span>Bucket<strong>{manifest.storage?.bucket ?? "bucket"}</strong></span>
            <span>Agent<strong>{manifest.agent?.mode ?? "unknown"}</strong></span>
            <span>Template<strong>{manifest.agent?.template ?? "template"}</strong></span>
            {typeof repairAttempts === "number" && (
              <span>Repairs<strong>{repairAttempts} / {maxRepairAttempts ?? repairAttempts}</strong></span>
            )}
            <span>Version<strong>{versionNumber ? `v${versionNumber}` : "v1"}</strong></span>
            <span>Cost<strong>{typeof costTokens === "number" ? `${costTokens} tokens` : "n/a"}</strong></span>
          </div>
          {(gdd || qa) && (
            <div className="agent-diagnostics" aria-label="Agent diagnostics">
              {gdd && (
                <div>
                  <ClipboardCheck size={16} />
                  <span>GDD: {gdd.title ?? "Untitled"}</span>
                  <strong>{gdd.genre ?? "game"} -&gt; {gdd.target ?? "html5"}</strong>
                </div>
              )}
              {qa && (
                <div>
                  <ShieldCheck size={16} />
                  <span>QA: {qa.passed ? "passed" : "failed"}</span>
                  <strong>{qa.checks?.length ?? 0} checks, {qa.html_bytes ?? 0} bytes</strong>
                </div>
              )}
            </div>
          )}
          {entryObject?.key && <p className="object-key">Entrypoint object: {entryObject.key}</p>}
          {manifest.safety?.status && (
            <p className="safety-line"><ShieldCheck size={15} />Safety: {manifest.safety.status}</p>
          )}
          {assets.length > 0 && (
            <ul className="manifest-assets">
              {assets.map((asset, index) => (
                <li key={asset.id ?? `${asset.file_name}-${index}`}>
                  {asset.file_url ? (
                    <a href={asset.file_url} target="_blank" rel="noreferrer">{asset.file_name ?? "asset"}</a>
                  ) : (
                    asset.file_name ?? "asset"
                  )}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
      {agentLogs.length > 0 && (
        <section className="agent-timeline" aria-label="Agent execution record">
          <div className="artifact-summary-title">
            <ClipboardCheck size={17} />
            <h3>Agent execution record</h3>
          </div>
          <ol>
            {agentLogs.map((entry, index) => (
              <li key={`${entry.agent ?? "agent"}-${entry.phase ?? index}-${index}`} className={`agent-step agent-step-${entry.status ?? "unknown"}`}>
                <span className="agent-step-index">{index + 1}</span>
                <span className="agent-step-copy">
                  <strong>{entry.agent ?? "Agent"}</strong>
                  <span>{entry.message ?? entry.phase ?? "Step recorded"}</span>
                  {entry.detail && <small>{entry.detail}</small>}
                </span>
                <span className="agent-step-status">{entry.status ?? "recorded"}</span>
              </li>
            ))}
          </ol>
        </section>
      )}
      {agentLogs.length === 0 && (
        <ol className="task-log">
          {visibleLogs.map((entry, index) => <li key={`${entry}-${index}`}>{entry}</li>)}
        </ol>
      )}
      {task.error_message && <p role="alert" className="error-text">{task.error_message}</p>}
      {task.status === "failed" && onRetry && (
        <button className="secondary-button" type="button" onClick={() => onRetry(task.id)}>
          Retry generation
        </button>
      )}
      {task.result_game_id && task.publication_status === "published" && (
        <Link className="primary-button" to={`/play/${task.result_game_id}`}>
          <ExternalLink size={16} />Play generated game
        </Link>
      )}
    </section>
  );
}
