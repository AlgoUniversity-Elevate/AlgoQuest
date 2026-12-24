// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useEffect, useState } from "react";
import { Link } from "react-router";
import {
  Sparkles,
  RotateCcw,
  ArrowRight,
  Clock,
  AlertTriangle,
  CheckCircle2,
} from "lucide-react";
import { Card, CardContent, Badge } from "~/components/ui";
import {
  api,
  type AdaptiveRecommendationsResponse,
} from "~/lib/api";

interface WhatToDoTodayWidgetProps {
  cohortSlug?: string;
}

export function WhatToDoTodayWidget({ cohortSlug }: WhatToDoTodayWidgetProps) {
  const [data, setData] = useState<AdaptiveRecommendationsResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    const load = async () => {
      try {
        const res = await api.getRecommendations(cohortSlug);
        if (active) {
          setData(res);
          setError(null);
        }
      } catch (err) {
        if (active) {
          setError(
            err instanceof Error ? err.message : "Unable to load recommendations",
          );
        }
      } finally {
        if (active) {
          setIsLoading(false);
        }
      }
    };
    load();
    return () => {
      active = false;
    };
  }, [cohortSlug]);

  if (isLoading) {
    return (
      <Card className="mb-8" data-testid="what-to-do-today-loading">
        <CardContent className="p-6">
          <div className="h-5 w-44 bg-surface-2 rounded animate-pulse mb-4" />
          <div className="space-y-3">
            <div className="h-14 bg-surface-2 rounded-lg animate-pulse" />
            <div className="h-14 bg-surface-2 rounded-lg animate-pulse" />
          </div>
        </CardContent>
      </Card>
    );
  }

  if (error || !data) {
    return null;
  }

  const { whatToDoToday, weakTopics } = data;
  if (whatToDoToday.length === 0 && weakTopics.length === 0) {
    return (
      <Card className="mb-8">
        <CardContent className="p-6 flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-green-500/10">
            <CheckCircle2 className="w-5 h-5 text-green-500" />
          </div>
          <div>
            <h2 className="text-base font-semibold text-foreground">
              What to Do Today
            </h2>
            <p className="text-sm text-muted">
              You are all caught up! Enroll in a course or keep exploring new lessons.
            </p>
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className="mb-8 border-primary/20" data-testid="what-to-do-today-widget">
      <CardContent className="p-6">
        <div className="flex items-center justify-between gap-4 mb-4 flex-wrap">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-lg bg-primary/10">
              <Sparkles className="w-5 h-5 text-primary" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-foreground">
                What to Do Today
              </h2>
              <p className="text-xs text-muted">
                Personalised path based on your quiz results, study time, and notes
              </p>
            </div>
          </div>

          {weakTopics.length > 0 && (
            <div className="flex items-center gap-1.5 flex-wrap">
              <AlertTriangle className="w-4 h-4 text-amber-500 shrink-0" />
              <span className="text-xs font-medium text-muted">Focus topics:</span>
              {weakTopics.slice(0, 3).map((topic) => (
                <Badge
                  key={topic.moduleId}
                  variant="default"
                  className="text-xs bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/20"
                >
                  {topic.moduleTitle}
                </Badge>
              ))}
            </div>
          )}
        </div>

        <div className="space-y-2.5">
          {whatToDoToday.map((item) => {
            const isRevision = item.type === "revision";
            return (
              <Link
                key={`${item.type}-${item.lessonId}`}
                to={item.url}
                className="flex items-center justify-between gap-4 p-3.5 rounded-xl border border-border/60 hover:border-primary/50 hover:bg-surface-2/50 transition-colors group"
              >
                <div className="flex items-start gap-3 min-w-0">
                  <div
                    className={`p-2 rounded-lg shrink-0 mt-0.5 ${
                      isRevision
                        ? "bg-amber-500/10 text-amber-500"
                        : "bg-primary/10 text-primary"
                    }`}
                  >
                    {isRevision ? (
                      <RotateCcw className="w-4 h-4" />
                    ) : (
                      <ArrowRight className="w-4 h-4" />
                    )}
                  </div>
                  <div className="min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="text-sm font-semibold text-foreground group-hover:text-primary transition-colors truncate">
                        {item.lessonTitle}
                      </span>
                      <Badge variant="default" className="text-[10px] px-1.5 py-0">
                        {isRevision ? "Revise" : "Next"}
                      </Badge>
                    </div>
                    <p className="text-xs text-muted mt-0.5 truncate">
                      {item.cohortName} · {item.moduleTitle} — {item.reason}
                    </p>
                  </div>
                </div>

                <div className="flex items-center gap-3 shrink-0">
                  <span className="hidden sm:inline-flex items-center gap-1 text-xs text-muted tabular-nums">
                    <Clock className="w-3.5 h-3.5" />
                    {item.estimatedMinutes} min
                  </span>
                  <ArrowRight className="w-4 h-4 text-muted group-hover:text-primary group-hover:translate-x-0.5 transition-all" />
                </div>
              </Link>
            );
          })}
        </div>
      </CardContent>
    </Card>
  );
}
