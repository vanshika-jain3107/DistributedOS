"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { fetchCurrentUser, loginUser, registerUser } from "./api";
import type { LoginRequest, RegisterRequest, User, UserRole } from "./types";

const TOKEN_STORAGE_KEY = "distributor_os_token";
const USER_STORAGE_KEY = "distributor_os_user";

interface AuthContextValue {
  user: User | null;
  token: string | null;
  isLoading: boolean;
  login: (payload: LoginRequest) => Promise<User>;
  register: (payload: RegisterRequest) => Promise<User>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function getRoleDashboardPath(role: UserRole): string {
  return role === "ADMIN" ? "/admin" : "/salesperson";
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const clearSession = useCallback(() => {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    localStorage.removeItem(USER_STORAGE_KEY);
    setToken(null);
    setUser(null);
  }, []);

  const persistSession = useCallback((accessToken: string, authUser: User) => {
    localStorage.setItem(TOKEN_STORAGE_KEY, accessToken);
    localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(authUser));
    setToken(accessToken);
    setUser(authUser);
  }, []);

  useEffect(() => {
    const storedToken = localStorage.getItem(TOKEN_STORAGE_KEY);
    if (!storedToken) {
      queueMicrotask(() => setIsLoading(false));
      return;
    }

    fetchCurrentUser(storedToken)
      .then((verifiedUser) => {
        persistSession(storedToken, verifiedUser);
      })
      .catch(() => {
        clearSession();
      })
      .finally(() => {
        setIsLoading(false);
      });
  }, [clearSession, persistSession]);

  const login = useCallback(
    async (payload: LoginRequest): Promise<User> => {
      const response = await loginUser(payload);
      persistSession(response.access_token, response.user);
      return response.user;
    },
    [persistSession],
  );

  const register = useCallback(
    async (payload: RegisterRequest): Promise<User> => {
      const response = await registerUser(payload);
      persistSession(response.access_token, response.user);
      return response.user;
    },
    [persistSession],
  );

  const logout = useCallback(() => {
    clearSession();
  }, [clearSession]);

  return (
    <AuthContext.Provider value={{ user, token, isLoading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used inside an AuthProvider");
  }
  return context;
}
