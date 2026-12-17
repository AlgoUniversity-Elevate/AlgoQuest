// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router";
import { CheckCircle2, Loader2, XCircle } from "lucide-react";
import { api, type NotificationUnsubscribeResponse } from "~/lib/api";

const unsubscribeRequests = new Map<
  string,
  Promise<NotificationUnsubscribeResponse>
>();

function submitUnsubscribe(token: string): Promise<NotificationUnsubscribeResponse> {
  const existing = unsubscribeRequests.get(token);
  if (existing) return existing;
  const request = api.unsubscribeNotification(token).finally(() => {
    unsubscribeRequests.delete(token);
  });
  unsubscribeRequests.set(token, request);
  return request;
}

export function meta() {
  return [{ title: "Unsubscribe — AlgoUniversity" }];
}

export default function NotificationUnsubscribePage() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token") ?? "";
  const [status, setStatus] = useState<"loading" | "success" | "error">(
    token ? "loading" : "error",
  );
  const [message, setMessage] = useState(
    token ? "" : "Missing unsubscribe token.",
  );
  const [notificationType, setNotificationType] = useState("");

  useEffect(() => {
    if (!token) return;
    let active = true;
    submitUnsubscribe(token)
      .then((res) => {
        if (!active) return;
        setNotificationType(res.notificationType);
        setStatus("success");
      })
      .catch((err) => {
        if (!active) return;
        setMessage(
          err instanceof Error
            ? err.message
            : "This unsubscribe link is invalid or has expired.",
        );
        setStatus("error");
      });
    return () => {
      active = false;
    };
  }, [token]);

  return (
    <div className="min-h-screen bg-background flex items-center justify-center px-4">
      <div className="w-full max-w-md rounded-2xl border border-border bg-surface-1 p-8 text-center shadow-lg">
        {status === "loading" ? (
          <>
            <Loader2 className="w-8 h-8 animate-spin text-primary mx-auto mb-4" />
            <h1 className="text-xl font-bold text-foreground">
              Updating your preferences...
            </h1>
          </>
        ) : status === "success" ? (
          <>
            <CheckCircle2 className="w-10 h-10 text-green-500 mx-auto mb-4" />
            <h1 className="text-xl font-bold text-foreground">
              You have been unsubscribed
            </h1>
            <p className="text-sm text-muted mt-2">
              Email notifications for{" "}
              <span className="font-medium text-foreground">
                {notificationType.replace(/_/g, " ")}
              </span>{" "}
              have been turned off.
            </p>
            <div className="mt-6 flex flex-col sm:flex-row items-center justify-center gap-3">
              <Link
                to="/profile?tab=settings"
                className="px-4 py-2 rounded-xl bg-primary text-white text-sm font-semibold hover:bg-primary/90 transition-colors"
              >
                Manage preferences
              </Link>
              <Link
                to="/"
                className="px-4 py-2 rounded-xl border border-border text-sm font-semibold text-foreground hover:bg-surface-2 transition-colors"
              >
                Back to home
              </Link>
            </div>
          </>
        ) : (
          <>
            <XCircle className="w-10 h-10 text-red-500 mx-auto mb-4" />
            <h1 className="text-xl font-bold text-foreground">
              Unsubscribe failed
            </h1>
            <p className="text-sm text-muted mt-2">{message}</p>
            <div className="mt-6">
              <Link
                to="/profile?tab=settings"
                className="inline-block px-4 py-2 rounded-xl bg-primary text-white text-sm font-semibold hover:bg-primary/90 transition-colors"
              >
                Manage preferences in profile
              </Link>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
