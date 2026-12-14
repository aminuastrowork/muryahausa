"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { WaveformCanvas } from "@/components/WaveformCanvas";
import { ApiError, fetchNextPrompt, loadStoredUser, uploadClipFlow } from "@/lib/api";
import { LOW_BANDWIDTH_AUDIO_BITS_PER_SEC, selectLowBandwidthMimeType } from "@/lib/audio";
import { DOMAIN_OPTIONS } from "@/lib/constants";
import { enqueueRecording } from "@/lib/offlineQueue";
import type { Domain, PromptItem, UserProfile } from "@/types/murya";

export default function RecordPage() {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [domain, setDomain] = useState<Domain | "">("");
  const [prompt, setPrompt] = useState<PromptItem | null>(null);
  const [loadingPrompt, setLoadingPrompt] = useState(false);

  const [isRecording, setIsRecording] = useState(false);
  const [elapsedSec, setElapsedSec] = useState(0);
  const [activeStream, setActiveStream] = useState<MediaStream | null>(null);
  const [recordedBlob, setRecordedBlob] = useState<Blob | null>(null);
  const [recordedMime, setRecordedMime] = useState<string>("audio/webm");
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [durationSec, setDurationSec] = useState<number>(0);

  const [submitting, setSubmitting] = useState(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const recorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const startMsRef = useRef<number>(0);

  const loadPrompt = useCallback(
    async (activeUser: UserProfile, selectedDomain: Domain | "", excludePromptId?: string) => {
      setLoadingPrompt(true);
      setErrorMsg(null);
      try {
        const next = await fetchNextPrompt({
          userId: activeUser.id,
          domain: selectedDomain || undefined,
          excludePromptId,
        });
        setPrompt(next);
      } catch (err) {
        setErrorMsg(err instanceof Error ? err.message : "Could not load prompt");
      } finally {
        setLoadingPrompt(false);
      }
    },
    []
  );

  useEffect(() => {
    const profile = loadStoredUser();
    setUser(profile);
    if (profile) {
      loadPrompt(profile, domain);
    }
    const onAuthChanged = () => setUser(loadStoredUser());
    window.addEventListener("murya-auth-changed", onAuthChanged);
    return () => window.removeEventListener("murya-auth-changed", onAuthChanged);
  }, [domain, loadPrompt]);

  useEffect(() => {
    if (!isRecording) return;
    const timer = window.setInterval(() => {
      setElapsedSec((Date.now() - startMsRef.current) / 1000);
    }, 200);
    return () => window.clearInterval(timer);
  }, [isRecording]);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      if (activeStream) {
        activeStream.getTracks().forEach((track) => track.stop());
      }
    };
  }, [previewUrl, activeStream]);

  async function startRecording() {
    setErrorMsg(null);
    setStatusMsg(null);
    if (previewUrl) {
      URL.revokeObjectURL(previewUrl);
      setPreviewUrl(null);
    }
    setRecordedBlob(null);
    setElapsedSec(0);

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mimeType = selectLowBandwidthMimeType();
      const recorder = new MediaRecorder(stream, {
        mimeType,
        audioBitsPerSecond: LOW_BANDWIDTH_AUDIO_BITS_PER_SEC,
      });

      chunksRef.current = [];
      startMsRef.current = Date.now();
      setRecordedMime(mimeType);
      setActiveStream(stream);

      recorder.ondataavailable = (ev) => {
        if (ev.data.size > 0) chunksRef.current.push(ev.data);
      };

      recorder.onstop = () => {
        const elapsed = Math.max(0.4, (Date.now() - startMsRef.current) / 1000);
        const blob = new Blob(chunksRef.current, { type: mimeType });
        setDurationSec(elapsed);
        setElapsedSec(elapsed);
        setRecordedBlob(blob);
        setPreviewUrl(URL.createObjectURL(blob));
        stream.getTracks().forEach((track) => track.stop());
        setActiveStream(null);
        setIsRecording(false);
      };

      recorderRef.current = recorder;
      recorder.start(250);
      setIsRecording(true);
    } catch {
      setErrorMsg("Microphone permission denied or unavailable on this browser.");
    }
  }

  function stopRecording() {
    if (recorderRef.current && recorderRef.current.state !== "inactive") {
      recorderRef.current.stop();
    }
  }

  async function submitRecording() {
    if (!user || !prompt || !recordedBlob) return;
    setSubmitting(true);
    setErrorMsg(null);

    const payload = {
      promptId: prompt.id,
      dialect: user.dialect,
      consentTier: user.consent_tier,
      contentType: recordedMime,
      durationSec,
      blob: recordedBlob,
    };

    try {
      if (!navigator.onLine) {
        throw new Error("offline");
      }
      await uploadClipFlow(payload);
      setStatusMsg("Saved to server cleanly! Loading next prompt...");
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        setErrorMsg("Session expired. Saved offline — please sign in again to sync.");
      } else {
        setStatusMsg("Saved offline to IndexedDB vault. It will auto-sync when online.");
      }
      await enqueueRecording({
        id: crypto.randomUUID(),
        prompt_id: prompt.id,
        prompt_text: prompt.text,
        dialect: user.dialect,
        consent_tier: user.consent_tier,
        content_type: recordedMime,
        duration_sec: durationSec,
        blob: recordedBlob,
        created_at: Date.now(),
      });
      window.dispatchEvent(new Event("murya-queue-updated"));
    } finally {
      setRecordedBlob(null);
      if (previewUrl) {
        URL.revokeObjectURL(previewUrl);
        setPreviewUrl(null);
      }
      setSubmitting(false);
      await loadPrompt(user, domain, prompt.id);
    }
  }

  if (!user) {
    return (
      <div className="cosmo-card space-y-3 rounded-3xl p-6 text-center shadow-cosmo">
        <p className="text-xs font-semibold uppercase tracking-widest text-cyan-300">
          Pilot Auth Required
        </p>
        <p className="text-sm text-slate-200">
          Sign in or create a contributor account so your recordings and points are saved safely.
        </p>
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
      <div className="flex items-center justify-between gap-2">
        <div>
          <h2 className="text-lg font-extrabold text-white">Yi Magana (Speak)</h2>
          <p className="text-xs text-slate-300">
            Dialect: <span className="font-semibold capitalize text-cyan-300">{user.dialect}</span>
          </p>
        </div>
        <span className="rounded-full border border-indigo-400/30 bg-slate-900/80 px-3 py-1 font-mono text-xs text-cyan-200">
          {elapsedSec.toFixed(1)}s / 60s
        </span>
      </div>

      {/* Mobile-friendly domain filter pills */}
      <div className="flex gap-1.5 overflow-x-auto pb-1" role="group" aria-label="Filter prompt domain">
        <button
          type="button"
          onClick={() => setDomain("")}
          className={`shrink-0 rounded-full border px-3 py-1.5 text-xs font-semibold ${
            domain === ""
              ? "border-cyan-400 bg-cyan-400/20 text-cyan-200"
              : "border-slate-700 bg-slate-900/60 text-slate-300"
          }`}
        >
          All
        </button>
        {DOMAIN_OPTIONS.map((opt) => (
          <button
            key={opt.value}
            type="button"
            onClick={() => setDomain(opt.value)}
            className={`shrink-0 rounded-full border px-3 py-1.5 text-xs font-semibold ${
              domain === opt.value
                ? "border-cyan-400 bg-cyan-400/20 text-cyan-200"
                : "border-slate-700 bg-slate-900/60 text-slate-300"
            }`}
          >
            {opt.label}
          </button>
        ))}
      </div>

      <section className="cosmo-card rounded-3xl p-5 shadow-cosmo">
        {loadingPrompt ? (
          <p className="py-6 text-center text-sm text-slate-400">Loading Hausa prompt...</p>
        ) : prompt ? (
          <div className="space-y-3">
            <div className="flex items-center gap-2 text-[11px]">
              <span className="rounded-full bg-emerald-500/20 px-2.5 py-0.5 font-bold uppercase text-emerald-300">
                {prompt.domain}
              </span>
              <span className="rounded-full bg-violet-500/20 px-2.5 py-0.5 font-medium capitalize text-violet-200">
                {prompt.dialect}
              </span>
            </div>
            <p className="text-xl font-bold leading-relaxed text-white">{prompt.text}</p>
          </div>
        ) : (
          <p className="py-6 text-center text-sm text-slate-400">No prompt loaded.</p>
        )}
      </section>

      <WaveformCanvas stream={activeStream} isRecording={isRecording} />

      {previewUrl && (
        <div className="cosmo-card rounded-2xl p-3">
          <p className="mb-1.5 text-xs font-semibold text-cyan-200">
            Preview ({durationSec.toFixed(1)}s • 24 kbps Opus)
          </p>
          <audio controls src={previewUrl} className="w-full" />
        </div>
      )}

      {statusMsg && (
        <p className="rounded-xl border border-emerald-400/40 bg-emerald-500/10 px-3 py-2 text-xs font-medium text-emerald-200">
          {statusMsg}
        </p>
      )}
      {errorMsg && (
        <p className="rounded-xl border border-rose-400/40 bg-rose-500/10 px-3 py-2 text-xs font-medium text-rose-200">
          {errorMsg}
        </p>
      )}

      {/* Thumb-zone cosmic recording controls */}
      <div className="flex flex-col items-center gap-3 pt-1">
        {!isRecording ? (
          <button
            type="button"
            disabled={!prompt || submitting}
            onClick={startRecording}
            className="flex h-20 w-20 items-center justify-center rounded-full border-2 border-cyan-300/70 bg-gradient-to-br from-emerald-500 to-cyan-500 text-xs font-extrabold text-slate-950 shadow-orb transition active:scale-95 disabled:opacity-50"
          >
            {recordedBlob ? "Re-rec" : "Record"}
          </button>
        ) : (
          <button
            type="button"
            onClick={stopRecording}
            className="flex h-20 w-20 animate-pulse items-center justify-center rounded-full border-2 border-rose-300 bg-rose-500 text-xs font-extrabold text-white shadow-[0_0_32px_rgba(244,63,94,0.6)] active:scale-95"
          >
            Stop
          </button>
        )}

        <div className="grid w-full grid-cols-2 gap-2.5">
          <button
            type="button"
            disabled={loadingPrompt || isRecording}
            onClick={() => loadPrompt(user, domain, prompt?.id)}
            className="min-h-[46px] rounded-2xl border border-slate-700 bg-slate-900/80 px-3 text-xs font-semibold text-slate-200 hover:border-cyan-400/60"
          >
            Skip Prompt
          </button>

          <button
            type="button"
            disabled={!recordedBlob || submitting}
            onClick={submitRecording}
            className="min-h-[46px] rounded-2xl bg-gradient-to-r from-violet-500 to-cyan-500 px-3 text-xs font-bold text-slate-950 disabled:opacity-40"
          >
            {submitting ? "Saving..." : "Save & Submit"}
          </button>
        </div>
      </div>
    </div>
  );
}
