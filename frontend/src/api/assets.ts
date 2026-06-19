import { API_BASE_URL, getToken } from "./client";
import { createResponseError } from "./errors";

export type UploadedAsset = {
  id: string;
  file_name: string;
  file_type: string;
  file_url: string;
};

export async function uploadAsset(file: File) {
  const form = new FormData();
  form.append("file", file);
  const token = getToken();
  const response = await fetch(`${API_BASE_URL}/api/assets/upload`, {
    method: "POST",
    headers: token ? { Authorization: `Bearer ${token}` } : {},
    body: form
  });
  if (!response.ok) {
    throw await createResponseError(response);
  }
  return response.json() as Promise<UploadedAsset>;
}
