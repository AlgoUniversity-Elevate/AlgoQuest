// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useState } from "react";
import type { MouseEvent } from "react";
import {
  Check,
  Play,
  Sparkles,
  Users,
  Code2,
  Trophy,
  BookOpen,
  Briefcase,
  Target,
  MessageSquare,
} from "lucide-react";
import { Section, Container, Modal } from "~/components/ui";
import { ScrollReveal } from "~/components/animations";
import type { ProgramOverviewConfig } from "~/lib/api";

interface EverythingYouNeedSectionProps {
  features: string[];
  programOverview?: ProgramOverviewConfig;
  cohortName?: string;
}

function getYouTubeVideoId(url: string): string | null {
  // Handle youtube.com/watch?v=ID
  const watchMatch = url.match(/[?&]v=([a-zA-Z0-9_-]+)/);
  if (watchMatch) return watchMatch[1];

  // Handle youtu.be/ID
  const shortMatch = url.match(/youtu\.be\/([a-zA-Z0-9_-]+)/);
  if (shortMatch) return shortMatch[1];

  // Handle youtube.com/embed/ID
  const embedMatch = url.match(/embed\/([a-zA-Z0-9_-]+)/);
  if (embedMatch) return embedMatch[1];

  return null;
}

function getYouTubeThumbnail(url: string): string {
  const videoId = getYouTubeVideoId(url);
  if (videoId) {
    return `https://img.youtube.com/vi/${videoId}/maxresdefault.jpg`;
  }
  return "";
}

function getYouTubeEmbedUrl(url: string): string {
  const videoId = getYouTubeVideoId(url);
  if (videoId) {
    return `https://www.youtube-nocookie.com/embed/${videoId}?autoplay=1&rel=0`;
  }
  return url;
}

const TILE_ICONS = [Sparkles, Users, Code2, Trophy, BookOpen, Briefcase, Target, MessageSquare];

/**
 * Bento layout: with 5+ features the first tile is a large hero tile, the next
 * four tuck beside it in a 2x2, and the rest fill two-up rows (an odd last tile
 * spans the full row). Fewer features simply split the row evenly.
 */
function getTileSpan(index: number, total: number): string {
  if (total >= 5) {
    if (index === 0) return "sm:col-span-2 lg:col-span-2 lg:row-span-2";
    if (index <= 4) return "";
    const isLastOdd = index === total - 1 && (total - 5) % 2 === 1;
    return isLastOdd ? "sm:col-span-2 lg:col-span-4" : "sm:col-span-1 lg:col-span-2";
  }
  const isLastOdd = index === total - 1 && total % 2 === 1;
  return isLastOdd ? "sm:col-span-2 lg:col-span-4" : "lg:col-span-2";
}

function handleSpotlight(e: MouseEvent<HTMLElement>) {
  const rect = e.currentTarget.getBoundingClientRect();
  e.currentTarget.style.setProperty("--spot-x", `${e.clientX - rect.left}px`);
  e.currentTarget.style.setProperty("--spot-y", `${e.clientY - rect.top}px`);
}

export function EverythingYouNeedSection({
  features,
  programOverview,
  cohortName = "an Engineer",
}: EverythingYouNeedSectionProps) {
  const [showVideoModal, setShowVideoModal] = useState(false);

  return (
    <Section variant="default" padding="lg" className="relative overflow-hidden bg-background">
      <div className="hero-aurora absolute inset-0 pointer-events-none opacity-60" aria-hidden="true" />
      <Container>
        <ScrollReveal>
          <h2 className="relative text-3xl lg:text-5xl font-bold text-foreground text-center mb-4">
            Everything You Need to Become{" "}
            <span className="hero-accent-text">{cohortName}</span>
          </h2>
          <p className="relative text-muted text-center max-w-xl mx-auto mb-12 lg:mb-16">
            One program, every tool you need to go from learning to shipping.
          </p>
        </ScrollReveal>

        <ul className="relative grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 lg:gap-4 grid-flow-dense list-none p-0 m-0">
          {features.map((item, index) => {
            const Icon = TILE_ICONS[index % TILE_ICONS.length];
            const isHero = features.length >= 5 && index === 0;
            return (
              <li
                key={index}
                onMouseMove={handleSpotlight}
                className={`bento-tile group relative overflow-hidden rounded-2xl border border-border bg-card p-5 lg:p-6 transition-colors duration-200 hover:border-primary/50 ${getTileSpan(index, features.length)} ${isHero ? "flex flex-col justify-between min-h-[260px] lg:min-h-[320px]" : "min-h-[132px]"}`}
              >
                <span className="bento-spotlight" aria-hidden="true" />
                <div className="relative flex items-start justify-between gap-4">
                  <div className="w-10 h-10 rounded-xl bg-primary/10 border border-primary/20 flex items-center justify-center text-primary transition-transform duration-300 group-hover:scale-110 group-hover:-rotate-3">
                    <Icon size={20} aria-hidden="true" />
                  </div>
                  <span className="font-mono text-xs text-muted-foreground tabular-nums" aria-hidden="true">
                    {String(index + 1).padStart(2, "0")}
                  </span>
                </div>

                <div className="relative mt-5">
                  <span
                    className={`block font-semibold text-foreground leading-snug ${isHero ? "font-serif text-2xl lg:text-4xl" : "text-base lg:text-lg"}`}
                  >
                    {item}
                  </span>
                </div>

                {isHero && (
                  <div className="relative mt-6 space-y-2" aria-hidden="true">
                    {[78, 56, 38].map((w, i) => (
                      <div key={w} className="flex items-center gap-2">
                        <span
                          className={`flex h-4 w-4 items-center justify-center rounded-full ${i < 2 ? "bg-primary text-white" : "border border-border"}`}
                        >
                          {i < 2 && <Check size={10} />}
                        </span>
                        <span className="h-1.5 rounded-full bg-border" style={{ width: `${w}%` }} />
                      </div>
                    ))}
                  </div>
                )}
              </li>
            );
          })}
        </ul>

        {/* Video Section */}
        {programOverview?.videoUrl && (
          <div className="max-w-5xl mx-auto mt-16 lg:mt-24">
            <button
              type="button"
              className="relative w-full rounded-2xl overflow-hidden bg-black/50 aspect-video shadow-[0_0_30px_rgba(239,68,68,0.3)] cursor-pointer group focus:outline-none focus-visible:ring-2 focus-visible:ring-primary"
              onClick={() => setShowVideoModal(true)}
              aria-label={`Play video: ${programOverview.title || "Program Overview"}`}
            >
              <img
                src={getYouTubeThumbnail(programOverview.videoUrl)}
                alt={programOverview.title || "Program Overview"}
                className="w-full h-full object-cover"
              />
              <span className="absolute inset-0 bg-black/40 flex items-center justify-center group-hover:bg-black/50 transition-colors" aria-hidden="true">
                <span className="w-20 h-20 lg:w-24 lg:h-24 rounded-full bg-gradient-to-r from-primary to-red-500 flex items-center justify-center group-hover:scale-110 transition-transform duration-300 shadow-[0_0_30px_rgba(239,68,68,0.6)]">
                  <Play className="w-10 h-10 lg:w-12 lg:h-12 text-white fill-white ml-1" />
                </span>
              </span>
            </button>

            {(programOverview.title || programOverview.subtitle) && (
              <div className="mt-4 text-center">
                {programOverview.title && (
                  <div className="text-foreground font-bold text-lg mb-1">
                    {programOverview.title}
                  </div>
                )}
                {programOverview.subtitle && (
                  <div className="text-muted text-sm">
                    {programOverview.subtitle}
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </Container>

      {/* Video Modal */}
      {programOverview?.videoUrl && (
        <Modal
          isOpen={showVideoModal}
          onClose={() => setShowVideoModal(false)}
          ariaLabel={programOverview.title || "Program Overview"}
          flush
          className="max-w-5xl bg-black border-white/10"
        >
          <div className="aspect-video w-full">
            <iframe
              width="100%"
              height="100%"
              src={getYouTubeEmbedUrl(programOverview.videoUrl)}
              title={programOverview.title || "Program Overview"}
              frameBorder="0"
              allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
              allowFullScreen
              className="w-full h-full rounded-xl"
            />
          </div>
        </Modal>
      )}
    </Section>
  );
}
