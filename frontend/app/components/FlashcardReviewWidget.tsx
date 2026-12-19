// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0

import { useEffect, useState } from "react";
import { Link } from "react-router";
import { Brain, ArrowRight, CheckCircle2, X } from "lucide-react";

import { api } from "~/lib/api";
import { useAuth } from "~/lib/auth";
import { Card, CardContent } from "~/components/ui";

export default function FlashcardReviewWidget() {
  const { user, isAuthenticated } = useAuth();

  const [count, setCount] = useState<number | null>(null);
  const [dismissed, setDismissed] = useState(false);
  const [failed, setFailed] = useState(false);

  const reminderKey = `flashcard-reminder-${user?.id}`;

  useEffect(() => {
    if (!isAuthenticated || !user) return;

    let active = true;

    setCount(null);
    setFailed(false);

    try {
      setDismissed(
        localStorage.getItem(reminderKey) === new Date().toDateString()
      );
    } catch {
      setDismissed(false);
    }

    api.getDueFlashcards()
      .then((data) => {
        if (active) setCount(data.count);
      })
      .catch(() => {
        if (active) setFailed(true);
      });

    return () => {
      active = false;
    };
  }, [isAuthenticated, user, reminderKey]);

  function dismissReminder() {
    setDismissed(true);

    try {
      localStorage.setItem(
        reminderKey,
        new Date().toDateString()
      );
    } catch {
      // Keep the reminder dismissed for this session.
    }
  }

  if (!isAuthenticated || !user) return null;

  if (failed) {
    return (
      <div className="mb-8">
        <Link to="/flashcards" className="text-primary font-medium">
          Open daily flashcard review
        </Link>
      </div>
    );
  }

  if (count === null) {
    return (
      <div
        aria-label="Loading flashcard reviews"
        className="h-32 rounded-xl bg-primary/5 animate-pulse mb-8"
      />
    );
  }

  return (
    <div className="mb-8">
      <Card>
        <CardContent className="p-6">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-5">

            <div className="flex items-center gap-4">
              <div className="p-4 rounded-2xl bg-primary/10">
                {count > 0 ? (
                  <Brain className="w-8 h-8 text-primary" />
                ) : (
                  <CheckCircle2 className="w-8 h-8 text-green-500" />
                )}
              </div>

              <div>
                <h2 className="text-lg font-bold text-foreground">
                  Daily Flashcard Review
                </h2>

                <p className="text-sm text-muted mt-1">
                  {count > 0
                    ? `${count} flashcard${count === 1 ? "" : "s"} due for review`
                    : "You're all caught up for today!"}
                </p>
              </div>
            </div>

            <Link
              to="/flashcards"
              className="inline-flex items-center justify-center gap-2 bg-primary text-white rounded-xl px-5 py-3 font-medium hover:opacity-90 transition-opacity"
            >
              {count > 0 ? "Start Review" : "View Reviews"}
              <ArrowRight className="w-4 h-4" />
            </Link>
          </div>

          {count > 0 && !dismissed && (
            <div className="mt-5 flex items-center justify-between gap-4 rounded-xl bg-primary/5 p-4">
              <p className="text-sm text-foreground">
                A quick review today can help maintain your learning streak.
              </p>

              <button
                onClick={dismissReminder}
                aria-label="Dismiss reminder for today"
                className="text-muted hover:text-foreground"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
