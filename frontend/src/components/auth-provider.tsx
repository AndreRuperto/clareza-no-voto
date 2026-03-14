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

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [token, setToken] = useState<string | null>(null);

  useEffect(() => {
    const stored = getStoredToken();
    if (stored) {
      setToken(stored);
      setUser(parseJwt(stored));
    }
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
      value={{ user, token, login, logout, isAuthenticated: !!token }}
    >
      {children}
    </AuthContext.Provider>
  );
}
