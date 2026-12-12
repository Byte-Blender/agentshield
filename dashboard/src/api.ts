import { getApiKey } from "./auth";
import type {
  Agent,
  AgentCreate,
  ApiKeyResponse,
  AssessmentCreate,
  AssessmentOut,
  AssessmentSummary,
  AttackCase,
} from "./types";

const API_BASE = (
  (import.meta.env.VITE_API_BASE as string | undefined) ?? "http://127.0.0.1:8000"
).replace(/\/+$/, "");

function authHeaders(): Record<string, string> {
  const apiKey = getApiKey();
  return apiKey ? { "X-API-Key": apiKey } : {};
}

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers);
  for (const [name, value] of Object.entries(authHeaders())) {
    headers.set(name, value);
  }
  if (init?.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const response = await fetch(`${API_BASE}${path}`, { ...init, headers });
  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = (await response.json()) as { detail?: unknown };
      if (typeof body.detail === "string") detail = body.detail;
      else if (body.detail !== undefined) detail = JSON.stringify(body.detail);
    } catch {
      // keep the status text
    }
    throw new ApiError(response.status, detail);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export const api = {
  register: (email: string, password: string) =>
    request<ApiKeyResponse>("/api/v1/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  login: (email: string, password: string) =>
    request<ApiKeyResponse>("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),

  agents: () => request<Agent[]>("/api/v1/agents"),
  availableModules: () => request<string[]>("/api/v1/agents/available"),
  createAgent: (payload: AgentCreate) =>
    request<Agent>("/api/v1/agents", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  assessments: () => request<AssessmentSummary[]>("/api/v1/assessments"),
  assessment: (id: number) => request<AssessmentOut>(`/api/v1/assessments/${id}`),
  createAssessment: (payload: AssessmentCreate) =>
    request<AssessmentSummary>("/api/v1/assessments", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  report: async (id: number): Promise<string> => {
    const response = await fetch(
      `${API_BASE}/api/v1/assessments/${id}/report`,
      { headers: authHeaders() },
    );
    if (!response.ok) throw new ApiError(response.status, response.statusText);
    return response.text();
  },
  reportPdf: async (id: number): Promise<Blob> => {
    const response = await fetch(
      `${API_BASE}/api/v1/assessments/${id}/report.pdf`,
      { headers: authHeaders() },
    );
    if (!response.ok) throw new ApiError(response.status, response.statusText);
    return response.blob();
  },

  attacks: (category?: string) =>
    request<AttackCase[]>(
      `/api/v1/attacks${category ? `?category=${encodeURIComponent(category)}` : ""}`,
    ),
  categories: () => request<string[]>("/api/v1/attacks/categories"),
};
