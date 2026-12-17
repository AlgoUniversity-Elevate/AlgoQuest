// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";

export const CONSENT_STORAGE_KEY = "algoquest-cookie-consent";
export const CONSENT_VERSION = 1;
export const OPEN_COOKIE_SETTINGS_EVENT = "algoquest:open-cookie-settings";

export interface ConsentPreferences {
  /** Strictly necessary cookies (auth session, security, consent storage). Always enabled. */
  necessary: true;
  /** Product analytics and error diagnostics (PostHog events, pageviews, exceptions). */
  analytics: boolean;
  /** Session replay recordings with inputs and PII masked. Requires analytics. */
  sessionReplay: boolean;
}

export interface ConsentRecord {
  version: number;
  preferences: ConsentPreferences;
  updatedAt: string;
}

export const DEFAULT_CONSENT_PREFERENCES: ConsentPreferences = {
  necessary: true,
  analytics: false,
  sessionReplay: false,
};

export const ALL_CONSENT_PREFERENCES: ConsentPreferences = {
  necessary: true,
  analytics: true,
  sessionReplay: true,
};

type ConsentListener = (record: ConsentRecord | null) => void;

let memoryConsent: ConsentRecord | null = null;
const listeners = new Set<ConsentListener>();

export function normalizeConsentPreferences(
  raw?: Partial<ConsentPreferences> | null
): ConsentPreferences {
  const analytics = Boolean(raw?.analytics);
  const sessionReplay = analytics && Boolean(raw?.sessionReplay);
  return {
    necessary: true,
    analytics,
    sessionReplay,
  };
}

function isValidConsentRecord(value: unknown): value is ConsentRecord {
  if (!value || typeof value !== "object") return false;
  const candidate = value as Partial<ConsentRecord>;
  if (candidate.version !== CONSENT_VERSION) return false;
  if (!candidate.preferences || typeof candidate.preferences !== "object") return false;
  if (typeof candidate.updatedAt !== "string") return false;
  return true;
}

function notifyListeners(record: ConsentRecord | null) {
  listeners.forEach((listener) => {
    try {
      listener(record);
    } catch {
      /* consent listeners must never break the UI */
    }
  });
}

export function readStoredConsent(): ConsentRecord | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(CONSENT_STORAGE_KEY);
    if (!raw) {
      return memoryConsent;
    }
    const parsed: unknown = JSON.parse(raw);
    if (!isValidConsentRecord(parsed)) {
      window.localStorage.removeItem(CONSENT_STORAGE_KEY);
      memoryConsent = null;
      return null;
    }
    const normalized: ConsentRecord = {
      version: CONSENT_VERSION,
      preferences: normalizeConsentPreferences(parsed.preferences),
      updatedAt: parsed.updatedAt,
    };
    memoryConsent = normalized;
    return normalized;
  } catch {
    try {
      window.localStorage.removeItem(CONSENT_STORAGE_KEY);
    } catch {
      /* ignore */
    }
    return memoryConsent;
  }
}

export function writeStoredConsent(
  prefs: Partial<ConsentPreferences>
): ConsentRecord {
  const record: ConsentRecord = {
    version: CONSENT_VERSION,
    preferences: normalizeConsentPreferences(prefs),
    updatedAt: new Date().toISOString(),
  };
  memoryConsent = record;
  if (typeof window !== "undefined") {
    try {
      window.localStorage.setItem(CONSENT_STORAGE_KEY, JSON.stringify(record));
    } catch {
      /* ignore storage quota or private browsing errors */
    }
  }
  notifyListeners(record);
  return record;
}

export function clearStoredConsent(): void {
  memoryConsent = null;
  if (typeof window !== "undefined") {
    try {
      window.localStorage.removeItem(CONSENT_STORAGE_KEY);
    } catch {
      /* ignore */
    }
  }
  notifyListeners(null);
}

export function getConsentPreferences(): ConsentPreferences | null {
  return readStoredConsent()?.preferences ?? null;
}

export function hasAnalyticsConsent(): boolean {
  return Boolean(getConsentPreferences()?.analytics);
}

export function hasSessionReplayConsent(): boolean {
  const prefs = getConsentPreferences();
  return Boolean(prefs?.analytics && prefs?.sessionReplay);
}

export function subscribeToConsent(listener: ConsentListener): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

export function openCookiePreferences(): void {
  if (typeof window === "undefined") return;
  window.dispatchEvent(new CustomEvent(OPEN_COOKIE_SETTINGS_EVENT));
}

export interface ConsentContextValue {
  consent: ConsentRecord | null;
  preferences: ConsentPreferences;
  hasDecided: boolean;
  hasHydrated: boolean;
  isBannerVisible: boolean;
  isPreferencesOpen: boolean;
  openPreferences: () => void;
  closePreferences: () => void;
  acceptAll: () => void;
  rejectAll: () => void;
  savePreferences: (prefs: { analytics: boolean; sessionReplay: boolean }) => void;
  revokeConsent: () => void;
}

const ConsentContext = createContext<ConsentContextValue | null>(null);

export function ConsentProvider({ children }: { children: ReactNode }) {
  const [consent, setConsent] = useState<ConsentRecord | null>(null);
  const [hasHydrated, setHasHydrated] = useState(false);
  const [isPreferencesOpen, setIsPreferencesOpen] = useState(false);

  useEffect(() => {
    setConsent(readStoredConsent());
    setHasHydrated(true);

    const unsubscribe = subscribeToConsent((next) => {
      setConsent(next);
    });

    const handleStorage = (event: StorageEvent) => {
      if (event.key === CONSENT_STORAGE_KEY || event.key === null) {
        if (event.newValue === null) {
          memoryConsent = null;
        }
        const next = readStoredConsent();
        setConsent(next);
        notifyListeners(next);
      }
    };

    const handleOpenPreferences = () => {
      setIsPreferencesOpen(true);
    };

    window.addEventListener("storage", handleStorage);
    window.addEventListener(OPEN_COOKIE_SETTINGS_EVENT, handleOpenPreferences);

    return () => {
      unsubscribe();
      window.removeEventListener("storage", handleStorage);
      window.removeEventListener(OPEN_COOKIE_SETTINGS_EVENT, handleOpenPreferences);
    };
  }, []);

  const openPreferences = useCallback(() => {
    setIsPreferencesOpen(true);
  }, []);

  const closePreferences = useCallback(() => {
    setIsPreferencesOpen(false);
  }, []);

  const acceptAll = useCallback(() => {
    writeStoredConsent(ALL_CONSENT_PREFERENCES);
    setIsPreferencesOpen(false);
  }, []);

  const rejectAll = useCallback(() => {
    writeStoredConsent(DEFAULT_CONSENT_PREFERENCES);
    setIsPreferencesOpen(false);
  }, []);

  const savePreferences = useCallback(
    (prefs: { analytics: boolean; sessionReplay: boolean }) => {
      writeStoredConsent(prefs);
      setIsPreferencesOpen(false);
    },
    []
  );

  const revokeConsent = useCallback(() => {
    writeStoredConsent(DEFAULT_CONSENT_PREFERENCES);
    setIsPreferencesOpen(false);
  }, []);

  const preferences = consent?.preferences ?? DEFAULT_CONSENT_PREFERENCES;
  const hasDecided = consent !== null;
  const isBannerVisible = hasHydrated && !hasDecided && !isPreferencesOpen;

  return (
    <ConsentContext.Provider
      value={{
        consent,
        preferences,
        hasDecided,
        hasHydrated,
        isBannerVisible,
        isPreferencesOpen,
        openPreferences,
        closePreferences,
        acceptAll,
        rejectAll,
        savePreferences,
        revokeConsent,
      }}
    >
      {children}
    </ConsentContext.Provider>
  );
}

export function useConsent(): ConsentContextValue {
  const context = useContext(ConsentContext);
  if (!context) {
    throw new Error("useConsent must be used within a ConsentProvider");
  }
  return context;
}

export function useOptionalConsent(): ConsentContextValue | null {
  return useContext(ConsentContext);
}
