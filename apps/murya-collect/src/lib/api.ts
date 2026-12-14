import type {
  AgeGroup,
  AuthSession,
  ConsentTier,
  Dialect,
  Domain,
  LeaderboardEntry,
  PresignResponse,
  PromptItem,
  UserProfile,
  ValidateClipItem,
  VoteDecision,
  VoteResponse,
} from "@/types/murya";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const SESSION_STORAGE_KEY = "murya_auth_session_v2";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export function loadAuthSession(): AuthSession | null {
  if (typeof window === "undefined") return null;
  const raw = window.localStorage.getItem(SESSION_STORAGE_KEY);
  if (!raw) return null;
  try {
    const parsed = JSON.parse(raw) as AuthSession;
    if (!parsed.access_token || !parsed.user?.id) return null;
    return parsed;
  } catch {
    return null;
  }
}

export function loadStoredUser(): UserProfile | null {
  return loadAuthSession()?.user ?? null;
}

export function saveAuthSession(session: AuthSession): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(SESSION_STORAGE_KEY, JSON.stringify(session));
  window.dispatchEvent(new Event("murya-auth-changed"));
}

export function clearAuthSession(): void {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem(SESSION_STORAGE_KEY);
  window.dispatchEvent(new Event("murya-auth-changed"));
}

async function requestJson<T>(
  path: string,
  init?: RequestInit & { auth?: boolean }
): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(init?.headers as Record<string, string> | undefined),
  };

  if (init?.auth) {
    const session = loadAuthSession();
    if (!session?.access_token) {
      throw new ApiError(401, "Please sign in to continue.");
    }
    headers.Authorization = `Bearer ${session.access_token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
  });

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const data = (await res.json()) as { detail?: string };
      if (data.detail) detail = data.detail;
    } catch {
      // ignore non-JSON error body
    }
    if (res.status === 401 && init?.auth) {
      clearAuthSession();
    }
    throw new ApiError(res.status, detail);
  }
  return (await res.json()) as T;
}

export async function registerUser(payload: {
  handle: string;
  password: string;
  dialect: Dialect;
  age_group: AgeGroup;
  consent_tier: ConsentTier;
}): Promise<AuthSession> {
  const session = await requestJson<AuthSession>("/v1/auth/register", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  saveAuthSession(session);
  return session;
}

export async function loginUser(payload: {
  handle: string;
  password: string;
}): Promise<AuthSession> {
  const session = await requestJson<AuthSession>("/v1/auth/login", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  saveAuthSession(session);
  return session;
}

export async function refreshCurrentUser(): Promise<UserProfile | null> {
  const session = loadAuthSession();
  if (!session) return null;
  try {
    const user = await requestJson<UserProfile>("/v1/auth/me", { auth: true });
    saveAuthSession({ ...session, user });
    return user;
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) {
      return null;
    }
    return session.user;
  }
}

export async function updateMyProfile(payload: {
  dialect: Dialect;
  age_group: AgeGroup;
  consent_tier: ConsentTier;
}): Promise<UserProfile> {
  const user = await requestJson<UserProfile>("/v1/users/me", {
    method: "PATCH",
    auth: true,
    body: JSON.stringify(payload),
  });
  const current = loadAuthSession();
  if (current) {
    saveAuthSession({ ...current, user });
  }
  return user;
}

export async function fetchNextPrompt(params: {
  dialect?: Dialect;
  domain?: Domain;
  userId?: string;
  excludePromptId?: string;
}): Promise<PromptItem> {
  const search = new URLSearchParams();
  if (params.dialect) search.set("dialect", params.dialect);
  if (params.domain) search.set("domain", params.domain);
  if (params.userId) search.set("user_id", params.userId);
  if (params.excludePromptId) search.set("exclude_prompt_id", params.excludePromptId);
  const query = search.toString();
  return requestJson<PromptItem>(`/v1/prompts/next${query ? `?${query}` : ""}`);
}

export async function uploadClipFlow(params: {
  promptId: string;
  dialect: Dialect;
  consentTier: ConsentTier;
  contentType: string;
  durationSec: number;
  blob: Blob;
}): Promise<void> {
  const presign = await requestJson<PresignResponse>("/v1/clips/presign", {
    method: "POST",
    auth: true,
    body: JSON.stringify({
      prompt_id: params.promptId,
      dialect: params.dialect,
      consent_tier: params.consentTier,
      content_type: params.contentType,
    }),
  });

  const putRes = await fetch(presign.upload_url, {
    method: "PUT",
    headers: { "Content-Type": params.contentType },
    body: params.blob,
  });

  if (!putRes.ok) {
    throw new ApiError(putRes.status, `Storage upload failed (${putRes.status})`);
  }

  await requestJson(`/v1/clips/${presign.clip_id}/complete`, {
    method: "POST",
    auth: true,
    body: JSON.stringify({
      duration_sec: Number(params.durationSec.toFixed(2)),
    }),
  });
}

export async function fetchNextValidationClip(dialect?: Dialect): Promise<ValidateClipItem> {
  const search = new URLSearchParams();
  if (dialect) search.set("dialect", dialect);
  const qs = search.toString();
  return requestJson<ValidateClipItem>(`/v1/clips/validate/next${qs ? `?${qs}` : ""}`, {
    auth: true,
  });
}

export async function submitValidationVote(params: {
  clipId: string;
  decision: VoteDecision;
  reason?: string;
}): Promise<VoteResponse> {
  return requestJson<VoteResponse>(`/v1/clips/${params.clipId}/vote`, {
    method: "POST",
    auth: true,
    body: JSON.stringify({
      decision: params.decision,
      reason: params.reason || null,
    }),
  });
}

export async function fetchLeaderboard(limit = 20): Promise<LeaderboardEntry[]> {
  return requestJson<LeaderboardEntry[]>(`/v1/leaderboard?limit=${limit}`);
}
