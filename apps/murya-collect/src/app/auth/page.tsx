"use client";

import { useRouter } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import {
  clearAuthSession,
  loadStoredUser,
  loginUser,
  refreshCurrentUser,
  registerUser,
  updateMyProfile,
} from "@/lib/api";
import { AGE_GROUP_OPTIONS, CONSENT_TIERS, DIALECT_OPTIONS } from "@/lib/constants";
import type { AgeGroup, ConsentTier, Dialect, UserProfile } from "@/types/murya";

type AuthTab = "login" | "register";

export default function AuthPage() {
  const router = useRouter();
  const [tab, setTab] = useState<AuthTab>("register");
  const [activeUser, setActiveUser] = useState<UserProfile | null>(null);

  const [handle, setHandle] = useState("");
  const [password, setPassword] = useState("");
  const [dialect, setDialect] = useState<Dialect>("kano");
  const [ageGroup, setAgeGroup] = useState<AgeGroup>("25-34");
  const [consentTier, setConsentTier] = useState<ConsentTier>("open_cc");

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    const queryTab = new URLSearchParams(window.location.search).get("mode");
    if (queryTab === "login" || queryTab === "register") {
      setTab(queryTab);
    }

    const syncUser = (u: UserProfile | null) => {
      setActiveUser(u);
      if (u) {
        setDialect(u.dialect);
        setAgeGroup(u.age_group);
        setConsentTier(u.consent_tier);
      }
    };

    syncUser(loadStoredUser());
    refreshCurrentUser().then((fresh) => {
      if (fresh) syncUser(fresh);
    });
  }, []);

  async function handleAuthSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setNotice(null);
    setSubmitting(true);
    try {
      if (tab === "login") {
        await loginUser({ handle: handle.trim(), password });
      } else {
        await registerUser({
          handle: handle.trim(),
          password,
          dialect,
          age_group: ageGroup,
          consent_tier: consentTier,
        });
      }
      router.push("/record");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleProfileUpdate(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setNotice(null);
    setSubmitting(true);
    try {
      const updated = await updateMyProfile({
        dialect,
        age_group: ageGroup,
        consent_tier: consentTier,
      });
      setActiveUser(updated);
      setNotice("Profile preferences saved.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update profile");
    } finally {
      setSubmitting(false);
    }
  }

  function handleLogout() {
    clearAuthSession();
    setActiveUser(null);
    setPassword("");
    setTab("login");
  }

  if (activeUser) {
    return (
      <form onSubmit={handleProfileUpdate} className="cosmo-card space-y-4 rounded-3xl p-5 shadow-cosmo">
        <div className="flex items-start justify-between gap-2">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-widest text-cyan-300">
              Signed In
            </p>
            <h2 className="text-xl font-extrabold text-white">@{activeUser.handle}</h2>
            <p className="text-xs text-emerald-300">{activeUser.points} points earned</p>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="min-h-[40px] rounded-xl border border-rose-400/40 bg-rose-500/10 px-3 text-xs font-semibold text-rose-200 hover:bg-rose-500/20"
          >
            Sign Out
          </button>
        </div>

        <div>
          <label htmlFor="profile-dialect" className="block text-xs font-semibold text-slate-300">
            Primary Dialect
          </label>
          <select
            id="profile-dialect"
            value={dialect}
            onChange={(e) => setDialect(e.target.value as Dialect)}
            className="mt-1.5 w-full rounded-xl border border-slate-700 bg-slate-950/90 px-3 py-3 text-sm text-white focus:border-cyan-400 focus:outline-none"
          >
            {DIALECT_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label} — {opt.region}
              </option>
            ))}
          </select>
        </div>

        <div>
          <span className="block text-xs font-semibold text-slate-300">Age Group</span>
          <div className="mt-1.5 grid grid-cols-4 gap-2">
            {AGE_GROUP_OPTIONS.map((age) => (
              <button
                key={age}
                type="button"
                onClick={() => setAgeGroup(age)}
                className={`min-h-[44px] rounded-xl border text-xs font-semibold ${
                  ageGroup === age
                    ? "border-cyan-400 bg-cyan-400/20 text-cyan-200"
                    : "border-slate-700 bg-slate-900/60 text-slate-300"
                }`}
              >
                {age}
              </button>
            ))}
          </div>
        </div>

        <fieldset className="space-y-2">
          <legend className="text-xs font-semibold text-slate-300">Consent Tier</legend>
          {CONSENT_TIERS.map((tier) => (
            <label
              key={tier.value}
              className={`flex cursor-pointer items-start gap-2.5 rounded-xl border p-3 ${
                consentTier === tier.value
                  ? "border-emerald-400/70 bg-emerald-500/10"
                  : "border-slate-700/80 bg-slate-950/50"
              }`}
            >
              <input
                type="radio"
                name="consent_tier"
                value={tier.value}
                checked={consentTier === tier.value}
                onChange={() => setConsentTier(tier.value)}
                className="mt-1 accent-emerald-400"
              />
              <span>
                <span className="block text-xs font-bold text-white">{tier.label}</span>
                <span className="block text-xs text-slate-300">{tier.description}</span>
              </span>
            </label>
          ))}
        </fieldset>

        {notice && (
          <p className="rounded-xl border border-emerald-400/40 bg-emerald-500/10 px-3 py-2 text-xs text-emerald-200">
            {notice}
          </p>
        )}
        {error && (
          <p className="rounded-xl border border-rose-400/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-200">
            {error}
          </p>
        )}

        <button
          type="submit"
          disabled={submitting}
          className="min-h-[48px] w-full rounded-2xl bg-gradient-to-r from-emerald-500 to-cyan-500 px-4 text-sm font-bold text-slate-950 disabled:opacity-60"
        >
          {submitting ? "Saving..." : "Save Preferences"}
        </button>
      </form>
    );
  }

  return (
    <form onSubmit={handleAuthSubmit} className="cosmo-card space-y-4 rounded-3xl p-5 shadow-cosmo">
      <div className="grid grid-cols-2 gap-1.5 rounded-2xl border border-slate-700/80 bg-slate-950/80 p-1">
        <button
          type="button"
          onClick={() => {
            setTab("register");
            setError(null);
          }}
          className={`min-h-[42px] rounded-xl text-xs font-bold transition ${
            tab === "register"
              ? "bg-gradient-to-r from-emerald-500 to-cyan-500 text-slate-950"
              : "text-slate-300"
          }`}
        >
          Create Account
        </button>
        <button
          type="button"
          onClick={() => {
            setTab("login");
            setError(null);
          }}
          className={`min-h-[42px] rounded-xl text-xs font-bold transition ${
            tab === "login"
              ? "bg-gradient-to-r from-emerald-500 to-cyan-500 text-slate-950"
              : "text-slate-300"
          }`}
        >
          Sign In
        </button>
      </div>

      <div>
        <h2 className="text-lg font-extrabold text-white">
          {tab === "register" ? "Join MuryaHausa" : "Welcome Back"}
        </h2>
        <p className="text-xs text-slate-300">
          {tab === "register"
            ? "Create a handle & PIN/password so your points and clips persist across devices."
            : "Sign in with your contributor handle and PIN/password."}
        </p>
      </div>

      <div>
        <label htmlFor="handle" className="block text-xs font-semibold text-slate-300">
          Contributor Handle
        </label>
        <input
          id="handle"
          type="text"
          required
          minLength={2}
          maxLength={64}
          pattern="^[a-zA-Z0-9_.\-]+$"
          autoComplete="username"
          placeholder="e.g. aminu_kano"
          value={handle}
          onChange={(e) => setHandle(e.target.value)}
          className="mt-1.5 w-full rounded-xl border border-slate-700 bg-slate-950/90 px-3 py-3 text-sm text-white placeholder:text-slate-500 focus:border-cyan-400 focus:outline-none"
        />
      </div>

      <div>
        <label htmlFor="password" className="block text-xs font-semibold text-slate-300">
          Password / PIN (min 6 characters)
        </label>
        <input
          id="password"
          type="password"
          required
          minLength={6}
          maxLength={128}
          autoComplete={tab === "login" ? "current-password" : "new-password"}
          placeholder="Enter password or 6-digit PIN"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          className="mt-1.5 w-full rounded-xl border border-slate-700 bg-slate-950/90 px-3 py-3 text-sm text-white placeholder:text-slate-500 focus:border-cyan-400 focus:outline-none"
        />
      </div>

      {tab === "register" && (
        <>
          <div>
            <label htmlFor="dialect" className="block text-xs font-semibold text-slate-300">
              Primary Dialect
            </label>
            <select
              id="dialect"
              value={dialect}
              onChange={(e) => setDialect(e.target.value as Dialect)}
              className="mt-1.5 w-full rounded-xl border border-slate-700 bg-slate-950/90 px-3 py-3 text-sm text-white focus:border-cyan-400 focus:outline-none"
            >
              {DIALECT_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label} — {opt.region}
                </option>
              ))}
            </select>
          </div>

          <div>
            <span className="block text-xs font-semibold text-slate-300">Age Group</span>
            <div className="mt-1.5 grid grid-cols-4 gap-2">
              {AGE_GROUP_OPTIONS.map((age) => (
                <button
                  key={age}
                  type="button"
                  onClick={() => setAgeGroup(age)}
                  className={`min-h-[44px] rounded-xl border text-xs font-semibold ${
                    ageGroup === age
                      ? "border-cyan-400 bg-cyan-400/20 text-cyan-200"
                      : "border-slate-700 bg-slate-900/60 text-slate-300"
                  }`}
                >
                  {age}
                </button>
              ))}
            </div>
          </div>

          <fieldset className="space-y-2">
            <legend className="text-xs font-semibold text-slate-300">Consent Tier</legend>
            {CONSENT_TIERS.map((tier) => (
              <label
                key={tier.value}
                className={`flex cursor-pointer items-start gap-2.5 rounded-xl border p-3 ${
                  consentTier === tier.value
                    ? "border-emerald-400/70 bg-emerald-500/10"
                    : "border-slate-700/80 bg-slate-950/50"
                }`}
              >
                <input
                  type="radio"
                  name="consent_tier"
                  value={tier.value}
                  checked={consentTier === tier.value}
                  onChange={() => setConsentTier(tier.value)}
                  className="mt-1 accent-emerald-400"
                />
                <span>
                  <span className="block text-xs font-bold text-white">{tier.label}</span>
                  <span className="block text-xs text-slate-300">{tier.description}</span>
                </span>
              </label>
            ))}
          </fieldset>
        </>
      )}

      {error && (
        <p className="rounded-xl border border-rose-400/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-200">
          {error}
        </p>
      )}

      <button
        type="submit"
        disabled={submitting}
        className="min-h-[50px] w-full rounded-2xl bg-gradient-to-r from-emerald-500 to-cyan-500 px-4 text-sm font-bold text-slate-950 shadow-cosmo disabled:opacity-60"
      >
        {submitting
          ? "Authenticating..."
          : tab === "register"
          ? "Create Account & Start Speaking"
          : "Sign In & Start Speaking"}
      </button>
    </form>
  );
}
