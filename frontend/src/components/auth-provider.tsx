"use client";

import { useCallback, useEffect, useState } from "react";
import {
  AuthContext,
  AuthUser,
  clearTokens,
  getStoredToken,
  parseJwt,
  storeTokens,
} from "@/lib/auth";

function isTokenExpired(token: string): boolean {
  try {
    const base64Url = token.split(".")[1];
    const base64 = base64Url.replace(/-/g, "+").replace(/_/g, "/");
    const payload = JSON.parse(atob(base64));
    if (!payload.exp) return false;
    // Consider expired if less than 60 seconds remaining
    return payload.exp * 1000 < Date.now() + 60_000;
  } catch {
    return true;
  }
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [pronto, setPronto] = useState(false);

  // O token só existe no localStorage, que o servidor não enxerga: ler na montagem, num efeito,
  // evita diferença de hidratação. Por isso o setState síncrono aqui é intencional.
  /* eslint-disable react-hooks/set-state-in-effect */
  useEffect(() => {
    const stored = getStoredToken();
    if (stored && !isTokenExpired(stored)) {
      setToken(stored);
      setUser(parseJwt(stored));
      setPronto(true);
      return;
    }

    // Access token missing or expired — try refresh
    const refreshToken = localStorage.getItem("refresh_token");
    if (refreshToken && !isTokenExpired(refreshToken)) {
      const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
      fetch(`${apiUrl}/auth/refresh`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: refreshToken }),
      })
        .then((res) => {
          if (!res.ok) throw new Error("Refresh failed");
          return res.json();
        })
        .then((data) => {
          if (data.access_token) {
            storeTokens(data.access_token, data.refresh_token);
            setToken(data.access_token);
            setUser(parseJwt(data.access_token));
          } else {
            clearTokens();
          }
        })
        .catch(() => clearTokens())
        .finally(() => setPronto(true));
    } else if (stored || refreshToken) {
      // Both expired
      clearTokens();
      setPronto(true);
    } else {
      setPronto(true);
    }
  }, []);
  /* eslint-enable react-hooks/set-state-in-effect */

  // Listen for token refresh events from api.ts
  useEffect(() => {
    function onTokenRefreshed() {
      const newToken = getStoredToken();
      if (newToken) {
        setToken(newToken);
        setUser(parseJwt(newToken));
      }
    }
    function onTokenExpired() {
      setToken(null);
      setUser(null);
    }
    window.addEventListener("token-refreshed", onTokenRefreshed);
    window.addEventListener("token-expired", onTokenExpired);
    return () => {
      window.removeEventListener("token-refreshed", onTokenRefreshed);
      window.removeEventListener("token-expired", onTokenExpired);
    };
  }, []);

  const login = useCallback((accessToken: string, refreshToken: string) => {
    storeTokens(accessToken, refreshToken);
    setToken(accessToken);
    setUser(parseJwt(accessToken));
  }, []);

  const logout = useCallback(() => {
    clearTokens();
    setToken(null);
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider
      value={{ user, token, login, logout, isAuthenticated: !!token, pronto }}
    >
      {children}
    </AuthContext.Provider>
  );
}
