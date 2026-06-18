import { apiFetch } from "./client";

export type GameListItem = {
  id: string;
  title: string;
  description: string;
  author_name: string;
  cover_url: string;
  play_url: string;
  tags: string[];
  play_count: number;
  published_at: string | null;
};

export type GameDetail = GameListItem & {
  manifest_url: string;
  like_count: number;
  favorite_count: number;
  liked: boolean;
  favorited: boolean;
};

export function listGames(params: { q?: string; tag?: string } = {}) {
  const search = new URLSearchParams();
  if (params.q) search.set("q", params.q);
  if (params.tag) search.set("tag", params.tag);
  const suffix = search.toString() ? `?${search.toString()}` : "";
  return apiFetch<{ items: GameListItem[] }>(`/api/games${suffix}`);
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
