"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import {
  fetchNextValidationClip,
  loadStoredUser,
  submitValidationVote,
} from "@/lib/api";
import type { UserProfile, ValidateClipItem, VoteDecision } from "@/types/murya";

const REJECT_REASONS = ["Background noise", "Wrong words", "Too quiet / clipped"];

export default function ValidatePage() {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [clip, setClip] = useState<ValidateClipItem | null>(null);
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [rejectReason, setRejectReason] = useState("");
  const [feedback, setFeedback] = useState<string | null>(null);
  const [emptyMessage, setEmptyMessage] = useState<string | null>(null);

  const loadNextClip = useCallback(async () => {
    setLoading(true);
    setEmptyMessage(null);
    setRejectReason("");
    try {
      const next = await fetchNextValidationClip();
      setClip(next);
    } catch (err) {
      setClip(null);
      setEmptyMessage(
        err instanceof Error ? err.message : "No pending clips available for validation right now."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const profile = loadStoredUser();
    setUser(profile);
    if (profile) {
      loadNextClip();
    }
    const onAuthChanged = () => setUser(loadStoredUser());
    window.addEventListener("murya-auth-changed", onAuthChanged);
    return () => window.removeEventListener("murya-auth-changed", onAuthChanged);
  }, [loadNextClip]);

  async function handleVote(decision: VoteDecision) {
    if (!user || !clip) return;
    setSubmitting(true);
    setFeedback(null);
    try {
      const result = await submitValidationVote({
        clipId: clip.clip_id,
        decision,
        reason: decision === "reject" ? rejectReason || undefined : undefined,
      });
      setFeedback(
        result.consensus_reached
          ? `Consensus reached (${result.status}). +2 points!`
          : "Vote recorded (+2 points). Loading next clip..."
      );
      await loadNextClip();
    } catch (err) {
      setFeedback(err instanceof Error ? err.message : "Failed to submit vote");
    } finally {
      setSubmitting(false);
    }
  }

  if (!user) {
    return (
      <div className="cosmo-card space-y-3 rounded-3xl p-6 text-center shadow-cosmo">
        <p className="text-sm text-slate-200">Sign in before validating peer recordings.</p>
        <Link
          href="/auth"
          className="inline-flex min-h-[46px] items-center justify-center rounded-2xl bg-gradient-to-r from-emerald-500 to-cyan-500 px-5 text-sm font-bold text-slate-950"
        >
          Sign In / Register
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-lg font-extrabold text-white">Tabbatar (Validate)</h2>
        <p className="text-xs text-slate-300">
          Listen closely and confirm whether the recording matches the prompt clearly.
        </p>
      </div>

      {feedback && (
        <p className="rounded-xl border border-emerald-400/40 bg-emerald-500/10 px-3 py-2 text-xs font-medium text-emerald-200">
          {feedback}
        </p>
      )}

      {loading ? (
        <div className="cosmo-card rounded-3xl p-6 text-center text-sm text-slate-400">
          Fetching next validation clip...
        </div>
      ) : clip ? (
        <section className="cosmo-card space-y-4 rounded-3xl p-5 shadow-cosmo">
          <div className="flex items-center justify-between text-xs">
            <div className="flex gap-2">
              <span className="rounded-full bg-emerald-500/20 px-2.5 py-0.5 font-bold uppercase text-emerald-300">
                {clip.domain}
              </span>
              <span className="rounded-full bg-violet-500/20 px-2.5 py-0.5 font-medium capitalize text-violet-200">
                {clip.dialect}
              </span>
            </div>
            <span className="text-slate-300">
              {clip.approve_count} yes / {clip.reject_count} no
            </span>
          </div>

          <p className="text-lg font-bold leading-relaxed text-white">{clip.prompt_text}</p>

          <audio controls preload="metadata" src={clip.audio_url} className="w-full" />

          <div>
            <p className="mb-1.5 text-xs font-medium text-slate-300">Optional reject reason:</p>
            <div className="flex flex-wrap gap-1.5">
              {REJECT_REASONS.map((reason) => (
                <button
                  key={reason}
                  type="button"
                  onClick={() => setRejectReason((prev) => (prev === reason ? "" : reason))}
                  className={`rounded-full border px-3 py-1 text-xs ${
                    rejectReason === reason
                      ? "border-rose-400 bg-rose-500/20 font-semibold text-rose-200"
                      : "border-slate-700 text-slate-300"
                  }`}
                >
                  {reason}
                </button>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3 pt-1">
            <button
              type="button"
              disabled={submitting}
              onClick={() => handleVote("reject")}
              className="min-h-[48px] rounded-2xl border border-rose-400/50 bg-rose-500/15 px-3 text-sm font-bold text-rose-200 hover:bg-rose-500/25 disabled:opacity-50"
            >
              Bai Dace Ba
            </button>
            <button
              type="button"
              disabled={submitting}
              onClick={() => handleVote("approve")}
              className="min-h-[48px] rounded-2xl bg-gradient-to-r from-emerald-500 to-cyan-500 px-3 text-sm font-bold text-slate-950 disabled:opacity-50"
            >
              Ya Dace
            </button>
          </div>
        </section>
      ) : (
        <div className="cosmo-card space-y-3 rounded-3xl p-6 text-center shadow-cosmo">
          <p className="text-sm text-slate-200">
            {emptyMessage || "All caught up! No clips waiting for your review."}
          </p>
          <button
            type="button"
            onClick={loadNextClip}
            className="min-h-[44px] rounded-xl border border-slate-600 bg-slate-900/80 px-4 text-xs font-semibold text-slate-200 hover:border-cyan-400"
          >
            Refresh Queue
          </button>
        </div>
      )}
    </div>
  );
}
