import { normalizeWorkspacePayload } from "@/lib/adapters";
import { SessionSummary, WorkspaceViewModel } from "@/lib/contracts";

const configuredBaseUrl = process.env.NEXT_PUBLIC_DECKI_API_BASE_URL?.replace(/\/$/, "");

function buildApiUrl(path: string) {
  if (configuredBaseUrl) {
    return `${configuredBaseUrl}${path}`;
  }

  return `/api${path}`;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const isFormData = typeof FormData !== "undefined" && init?.body instanceof FormData;
  const response = await fetch(buildApiUrl(path), {
    ...init,
    headers: {
      ...(isFormData ? {} : { "Content-Type": "application/json" }),
      ...(init?.headers ?? {}),
    },
    cache: "no-store",
  });

  if (!response.ok) {
    let errorMessage = `Request failed with status ${response.status}`;
    try {
      const payload = (await response.json()) as { error?: string; detail?: string };
      errorMessage = payload.detail ?? payload.error ?? errorMessage;
    } catch {
      // Fall back to the generic status message when no JSON payload is available.
    }
    throw new Error(errorMessage);
  }

  return (await response.json()) as T;
}

export async function fetchSessions(): Promise<SessionSummary[]> {
  const payload = await request<{ sessions?: SessionSummary[] } | SessionSummary[]>("/sessions");

  return Array.isArray(payload) ? payload : payload.sessions ?? [];
}

export async function fetchWorkspace(sessionId: string): Promise<WorkspaceViewModel> {
  const payload = await request<unknown>(`/workspaces/${sessionId}`);

  return normalizeWorkspacePayload(payload);
}

export async function createWorkspaceSession(
  file: File,
  title?: string
): Promise<WorkspaceViewModel> {
  const formData = new FormData();
  formData.append("file", file);
  if (title?.trim()) {
    formData.append("title", title.trim());
  }

  const payload = await request<unknown>("/sessions", {
    method: "POST",
    body: formData,
  });

  return normalizeWorkspacePayload(payload);
}

export async function sendWorkspaceMessage(
  sessionId: string,
  content: string
): Promise<WorkspaceViewModel> {
  const payload = await request<unknown>(`/workspaces/${sessionId}/messages`, {
    method: "POST",
    body: JSON.stringify({ content }),
  });

  return normalizeWorkspacePayload(payload);
}
