"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { apiRequest } from "../lib/api";

type Account = { email: string };

export function AuthStatus() {
  const [account, setAccount] = useState<Account | null>(null);
  const [loaded, setLoaded] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    apiRequest<Account>("/auth/me")
      .then(setAccount)
      .catch(() => setAccount(null))
      .finally(() => setLoaded(true));
  }, []);

  async function signOut() {
    setBusy(true);
    try {
      await apiRequest<void>("/auth/logout", { method: "POST" });
      setAccount(null);
    } finally {
      setBusy(false);
    }
  }

  if (!loaded) return <span className="auth-nav-muted">Account</span>;
  if (!account) return <><Link className="auth-nav-link" href="/auth/login">Sign in</Link><Link className="auth-nav-link" href="/auth/register">Create account</Link></>;
  return <><span className="auth-nav-email">{account.email}</span><button className="auth-nav-link auth-nav-button" onClick={signOut} disabled={busy}>{busy ? "Signing out…" : "Sign out"}</button></>;
}
