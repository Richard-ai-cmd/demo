import { API_BASE_URL, apiFetch, getToken } from "./client";
import { createResponseError } from "./errors";

export type GameListItem = {
  id: string;
  title: string;
  description: string;
  source_prompt: string | null;
  author_id: string;
  author_name: string;
  cover_url: string;
  play_url: string;
  tags: string[];
  status: "published" | "draft";
  play_count: number;
  like_count: number;
  favorite_count: number;
  liked: boolean;
  favorited: boolean;
  published_at: string | null;
};

export type GameDetail = GameListItem & {
  manifest_url: string;
  is_owner: boolean;
};

export function listGames(params: { q?: string; tag?: string } = {}) {
  const search = new URLSearchParams();
  if (params.q) search.set("q", params.q);
  if (params.tag) search.set("tag", params.tag);
  const suffix = search.toString() ? `?${search.toString()}` : "";
  return apiFetch<{ items: GameListItem[] }>(`/api/games${suffix}`);
}

export function listTags() {
  return apiFetch<{ items: string[] }>("/api/games/tags");
}

export function listMyGames() {
  return apiFetch<{ items: GameListItem[] }>("/api/games/mine");
}

export function listFavoriteGames() {
  return apiFetch<{ items: GameListItem[] }>("/api/games/favorites");
}

export function getGame(id: string) {
  return apiFetch<GameDetail>(`/api/games/${id}`);
}

export function recordPlay(id: string) {
  return apiFetch<{ play_count: number }>(`/api/games/${id}/play`, { method: "POST" });
}

export function toggleLike(id: string) {
  return apiFetch<{ liked: boolean }>(`/api/games/${id}/like`, { method: "POST" });
}

export function toggleFavorite(id: string) {
  return apiFetch<{ favorited: boolean }>(`/api/games/${id}/favorite`, { method: "POST" });
}

export async function publishGame(id: string, cover?: File | null) {
  if (!cover) {
    return apiFetch<GameDetail>(`/api/games/${id}/publish`, { method: "POST" });
  }
  const token = getToken();
  const formData = new FormData();
  formData.append("cover", cover);
  const response = await fetch(`${API_BASE_URL}/api/games/${id}/publish`, {
    method: "POST",
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : {})
    },
    body: formData
  });
  if (!response.ok) {
    throw await createResponseError(response);
  }
  return response.json() as Promise<GameDetail>;
}

export function unpublishGame(id: string) {
  return apiFetch<GameDetail>(`/api/games/${id}/unpublish`, { method: "POST" });
}

export async function deleteGame(id: string) {
  const token = getToken();
  const response = await fetch(`${API_BASE_URL}/api/games/${id}`, {
    method: "DELETE",
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : {})
    }
  });
  if (!response.ok) {
    throw await createResponseError(response);
  }
}
