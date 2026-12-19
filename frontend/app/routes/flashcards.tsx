// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0

import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router";
import {
  ArrowLeft,
  Brain,
  Flame,
  CheckCircle2,
  Loader2,
} from "lucide-react";

import { api, type Flashcard } from "~/lib/api";
import { useAuth } from "~/lib/auth";
import { Card, CardContent, Button } from "~/components/ui";

export function meta() {
  return [{ title: "Daily Review - AlgoUniversity" }];
}

const ratings = [
  { value: 0, label: "Forgot", color: "text-red-500" },
  { value: 1, label: "Incorrect", color: "text-orange-500" },
  { value: 2, label: "Almost", color: "text-yellow-500" },
  { value: 3, label: "Hard", color: "text-blue-500" },
  { value: 4, label: "Good", color: "text-green-500" },
  { value: 5, label: "Perfect", color: "text-purple-500" },
];

export default function Flashcards() {
  const navigate = useNavigate();
  const { isAuthenticated, isLoading: authLoading } = useAuth();

  const [cards, setCards] = useState<Flashcard[]>([]);
  const [index, setIndex] = useState(0);
  const [revealed, setRevealed] = useState(false);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [streak, setStreak] = useState<number | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (authLoading) return;

    if (!isAuthenticated) {
      navigate("/signin?redirect=/flashcards");
      return;
    }

    let active = true;

    api.getDueFlashcards()
      .then((data) => {
        if (active) setCards(data.flashcards);
      })
      .catch(() => {
        if (active) setError("Unable to load flashcards.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [authLoading, isAuthenticated, navigate]);

  const currentCard = cards[index];

  const progress = cards.length
    ? Math.round((index / cards.length) * 100)
    : 0;

  async function handleReview(quality: number) {
    if (!currentCard || submitting || !revealed) return;

    setSubmitting(true);
    setError("");

    try {
      const result = await api.reviewFlashcard(
        currentCard.id,
        quality
      );

      setStreak(result.streakDay);
      setIndex((previous) => previous + 1);
      setRevealed(false);
    } catch {
      setError("Unable to save your review. Please try again.");
    } finally {
      setSubmitting(false);
    }
  }

  if (loading || authLoading || !isAuthenticated) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-primary" />
      </div>
    );
  }

  return (
    <main className="min-h-screen bg-background px-4 py-12">
      <div className="max-w-3xl mx-auto">

        <Link
          to="/dashboard"
          className="inline-flex items-center gap-2 text-muted hover:text-primary"
        >
          <ArrowLeft className="w-4 h-4" />
          Back to Dashboard
        </Link>

        <div className="flex items-center justify-between gap-4 mt-8 mb-8">
          <div>
            <h1 className="text-3xl font-bold text-foreground">
              Daily Review
            </h1>
            <p className="text-muted mt-2">
              Strengthen what you have learned.
            </p>
          </div>

          {streak !== null && (
            <div className="flex items-center gap-2 bg-orange-500/10 text-orange-500 px-4 py-2 rounded-xl">
              <Flame className="w-5 h-5" />
              {streak} day streak
            </div>
          )}
        </div>

        {error && (
          <div
            role="alert"
            className="mb-6 rounded-xl bg-red-500/10 p-4 text-red-500"
          >
            {error}
            <button
              onClick={() => window.location.reload()}
              className="ml-3 underline"
            >
              Reload
            </button>
          </div>
        )}

        {currentCard ? (
          <>
            <div className="flex justify-between text-sm text-muted mb-3">
              <span>Card {index + 1} of {cards.length}</span>
              <span>{progress}% completed</span>
            </div>

            <div className="h-2 bg-primary/10 rounded-full overflow-hidden mb-8">
              <div
                className="h-full bg-primary rounded-full transition-all duration-500"
                style={{ width: `${progress}%` }}
              />
            </div>

            <Card>
              <CardContent className="p-8 md:p-12 text-center">
                <Brain className="w-12 h-12 text-primary mx-auto mb-6" />

                <p className="text-xs uppercase tracking-widest text-muted">
                  Question
                </p>

                <h2 className="text-2xl font-semibold my-8 whitespace-pre-wrap break-words">
                  {currentCard.front}
                </h2>

                {!revealed ? (
                  <Button onClick={() => setRevealed(true)}>
                    Reveal Answer
                  </Button>
                ) : (
                  <div>
                    <div className="border-t border-primary/20 pt-6">
                      <p className="text-xs uppercase tracking-widest text-muted">
                        Answer
                      </p>

                      <p className="text-lg mt-4 mb-8 whitespace-pre-wrap break-words">
                        {currentCard.back}
                      </p>
                    </div>

                    <p className="text-sm text-muted mb-4">
                      How well did you remember?
                    </p>

                    <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
                      {ratings.map((rating) => (
                        <button
                          key={rating.value}
                          disabled={submitting}
                          onClick={() => handleReview(rating.value)}
                          className="rounded-xl border border-primary/20 p-4 hover:bg-primary/10 hover:border-primary transition-all disabled:opacity-50"
                        >
                          <span className={`block text-xl font-bold ${rating.color}`}>
                            {rating.value}
                          </span>
                          <span className="text-sm">{rating.label}</span>
                        </button>
                      ))}
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          </>
        ) : !error ? (
          <Card>
            <CardContent className="p-12 text-center">
              <CheckCircle2 className="w-16 h-16 text-green-500 mx-auto mb-6" />

              <h2 className="text-2xl font-bold mb-3">
                {cards.length > 0
                  ? "Review complete!"
                  : "You're all caught up!"}
              </h2>

              <p className="text-muted mb-8">
                {cards.length > 0
                  ? `You reviewed ${cards.length} cards this session.`
                  : "No flashcards are due right now."}
              </p>

              <Link
                to="/dashboard"
                className="text-primary font-semibold hover:underline"
              >
                Return to Dashboard
              </Link>
            </CardContent>
          </Card>
        ) : null}
      </div>
    </main>
  );
}
