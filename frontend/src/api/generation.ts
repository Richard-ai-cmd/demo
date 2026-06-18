import { apiFetch } from "./client";

export type GenerationTask = {
  id: string;
  prompt: string;
  status: "pending" | "running" | "succeeded" | "failed";
  progress: number;
  logs: string;
  result_game_id: string | null;
  error_message: string | null;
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

export function retryGenerationTask(id: string) {
  return apiFetch<GenerationTask>(`/api/generation-tasks/${id}/retry`, { method: "POST" });
}
