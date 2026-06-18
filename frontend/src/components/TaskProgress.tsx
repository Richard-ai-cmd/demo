import { CheckCircle2, ExternalLink } from "lucide-react";
import { Link } from "react-router-dom";
import type { GenerationTask } from "../api/generation";

export function TaskProgress({ task, onRetry }: { task: GenerationTask; onRetry?: (taskId: string) => void }) {
  let logs: string[] = [];
  try {
    logs = JSON.parse(task.logs);
  } catch {
    logs = [task.logs];
  }

  return (
    <section className="task-panel">
      <div className="task-header">
        <CheckCircle2 size={20} />
        <div>
          <h2>Generation task</h2>
          <p>Status: {task.status}</p>
        </div>
      </div>
      <progress value={task.progress} max={100} />
      <ol className="task-log">
        {logs.map((entry, index) => <li key={`${entry}-${index}`}>{entry}</li>)}
      </ol>
      {task.error_message && <p role="alert" className="error-text">{task.error_message}</p>}
      {task.status === "failed" && onRetry && (
        <button className="secondary-button" type="button" onClick={() => onRetry(task.id)}>
          Retry generation
        </button>
      )}
      {task.result_game_id && (
        <Link className="primary-button" to={`/play/${task.result_game_id}`}>
          <ExternalLink size={16} />Play generated game
        </Link>
      )}
    </section>
  );
}
