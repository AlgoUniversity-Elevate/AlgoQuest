// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { createContext, useContext, useState, useEffect, useCallback, type ReactNode } from "react";
import { api, type User } from "~/lib/api";
import { getDeviceIdentity } from "~/lib/device";

const AUTH_TOKEN_KEY = "auth_token";

export interface AuthContextValue {
  user: User | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  signup: (name: string, email: string, phone: string, password: string, referralCode?: string) => Promise<void>;
  logout: () => Promise<void>;
  requestOtp: (email: string) => Promise<{ message: string }>;
  loginWithOtp: (email: string, otp: string) => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  // Check for existing session on mount
  useEffect(() => {
    const checkAuth = async () => {
      const token = localStorage.getItem(AUTH_TOKEN_KEY);
      if (!token) {
        setIsLoading(false);
        return;
      }

      try {
        const response = await api.getCurrentUser();
        setUser(response.user);
      } catch (error) {
        // Token is invalid or expired
        localStorage.removeItem(AUTH_TOKEN_KEY);
      } finally {
        setIsLoading(false);
      }
    };

    checkAuth();
  }, []);

  // The api.ts fetch interceptor dispatches this when a silent token refresh
  // fails (expired/revoked/reused refresh cookie) — force the user back to
  // a logged-out state without an import cycle between api.ts and this module.
  useEffect(() => {
    const handleForcedLogout = () => setUser(null);
    window.addEventListener("auth:logout", handleForcedLogout);
    return () => window.removeEventListener("auth:logout", handleForcedLogout);
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const { deviceUuid, fingerprintHash } = await getDeviceIdentity();
    const response = await api.login(email, password, deviceUuid, fingerprintHash);
    localStorage.setItem(AUTH_TOKEN_KEY, response.token);
    setUser(response.user);
  }, []);

  const signup = useCallback(async (name: string, email: string, phone: string, password: string, referralCode?: string) => {
    const { deviceUuid, fingerprintHash } = await getDeviceIdentity();
    const response = await api.signup(name, email, phone, password, deviceUuid, fingerprintHash, referralCode);
    localStorage.setItem(AUTH_TOKEN_KEY, response.token);
    setUser(response.user);
  }, []);

  const requestOtp = useCallback(async (email: string) => {
    return api.requestLoginOtp(email);
  }, []);

  const loginWithOtp = useCallback(async (email: string, otp: string) => {
    const { deviceUuid, fingerprintHash } = await getDeviceIdentity();
    const response = await api.verifyLoginOtp(email, otp, deviceUuid, fingerprintHash);
    localStorage.setItem(AUTH_TOKEN_KEY, response.token);
    setUser(response.user);
  }, []);

  const logout = useCallback(async () => {
    try {
      await api.logout();
    } catch (error) {
      // Ignore logout errors - we'll clear local state anyway
    } finally {
      localStorage.removeItem(AUTH_TOKEN_KEY);
      localStorage.removeItem("algoquest_recent_lessons_v1");
      setUser(null);
    }
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        isLoading,
        isAuthenticated: !!user,
        login,
        signup,
        logout,
        requestOtp,
        loginWithOtp,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
