export type Dialect = "kano" | "sokoto" | "zaria" | "bauchi" | "engausa";
export type Domain = "general" | "fintech" | "agri" | "health";
export type ConsentTier = "open_cc" | "research_only" | "commercial_partner";
export type AgeGroup = "18-24" | "25-34" | "35-44" | "45+";
export type VoteDecision = "approve" | "reject";

export interface UserProfile {
  id: string;
  handle: string;
  dialect: Dialect;
  age_group: AgeGroup;
  consent_tier: ConsentTier;
  points: number;
  created_at: string;
}

export interface AuthSession {
  access_token: string;
  token_type: string;
  user: UserProfile;
}

export interface PromptItem {
  id: string;
  text: string;
  dialect: Dialect;
  domain: Domain;
}

export interface PresignResponse {
  clip_id: string;
  object_key: string;
  upload_url: string;
  expires_in: number;
  status: string;
}

export interface ValidateClipItem {
  clip_id: string;
  prompt_id: string;
  prompt_text: string;
  dialect: Dialect;
  domain: Domain;
  duration_sec: number | null;
  audio_url: string;
  approve_count: number;
  reject_count: number;
}

export interface VoteResponse {
  clip_id: string;
  status: string;
  approve_count: number;
  reject_count: number;
  consensus_reached: boolean;
}

export interface LeaderboardEntry {
  rank: number;
  user_id: string;
  handle: string;
  dialect: Dialect;
  points: number;
  submitted_clips: number;
  validated_clips: number;
  votes_cast: number;
}

export interface QueuedRecording {
  id: string;
  prompt_id: string;
  prompt_text: string;
  dialect: Dialect;
  consent_tier: ConsentTier;
  content_type: string;
  duration_sec: number;
  blob: Blob;
  created_at: number;
}
