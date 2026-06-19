import { apiFetch } from "./client";
import { API_BASE_URL, getToken } from "./client";
import { createResponseError } from "./errors";

export type ArtifactManifest = {
  schema_version?: string;
  storage?: {
    provider?: string;
    bucket?: string;
    public_base_url?: string;
    objects?: Record<string, {
      key?: string;
      url?: string;
      content_type?: string;
      size_bytes?: number;
    }>;
  };
  agent?: {
    mode?: string;
    template?: string;
    steps?: string[];
    repair_attempts?: number;
    max_repair_attempts?: number;
  };
  gdd?: {
    schema_version?: string;
    title?: string;
    genre?: string;
    target?: string;
  };
  qa?: {
    passed?: boolean;
    checks?: string[];
    failed_checks?: string[];
    html_bytes?: number;
  };
  safety?: {
    status?: string;
    checks?: string[];
  };
  cost?: {
    estimated_tokens?: number;
    estimated_usd?: number;
    currency?: string;
  };
  version?: {
    number?: number;
    remix_of?: string | null;
  };
  assets?: Array<{
    id?: string;
    file_name?: string;
    file_type?: string;
    file_url?: string;
  }>;
};

export type GenerationTask = {
  id: string;
  prompt: string;
  status: "pending" | "running" | "succeeded" | "failed";
  status_message?: string | null;
  progress: number;
  logs: string;
  result_game_id: string | null;
  publication_status?: "published" | "draft" | null;
  error_message: string | null;
  artifact_manifest?: ArtifactManifest;
};

export type GenerationLogEntry = string | {
  agent?: string;
  phase?: string;
  status?: "running" | "completed" | "failed" | string;
  message?: string;
  detail?: string;
};

export type GenerationTaskListResponse = {
  items: GenerationTask[];
};

export function createGenerationTask(payload: { prompt: string; title?: string; tags: string[]; asset_ids?: string[] }) {
  return apiFetch<GenerationTask>("/api/generation-tasks", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export function getGenerationTask(id: string) {
  return apiFetch<GenerationTask>(`/api/generation-tasks/${id}`);
}

export function listGenerationTasks() {
  return apiFetch<GenerationTaskListResponse>("/api/generation-tasks");
}

export function retryGenerationTask(id: string) {
  return apiFetch<GenerationTask>(`/api/generation-tasks/${id}/retry`, { method: "POST" });
}

export async function deleteGenerationTask(id: string) {
  const token = getToken();
  const response = await fetch(`${API_BASE_URL}/api/generation-tasks/${id}`, {
    method: "DELETE",
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : {})
    }
  });
  if (!response.ok) {
    throw await createResponseError(response);
  }
}
