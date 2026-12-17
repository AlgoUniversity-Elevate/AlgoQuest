// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useRef, useState } from "react";
import { ChevronLeft, ChevronRight, Play } from "lucide-react";
import { Section, Container, Modal } from "~/components/ui";
import { ScrollReveal } from "~/components/animations";
import type { MentorInsight, MentorInsightsConfig } from "~/lib/api";

interface MentorInsightsSectionProps {
  insights: MentorInsight[];
  config?: MentorInsightsConfig;
}

function getYouTubeEmbedUrl(url: string): string {
  // Handle YouTube Shorts
  const shortMatch = url.match(/shorts\/([a-zA-Z0-9_-]+)/);
  if (shortMatch) {
    return `https://www.youtube.com/embed/${shortMatch[1]}`;
  }

  // Handle regular YouTube watch URLs
  const watchMatch = url.match(/[?&]v=([a-zA-Z0-9_-]+)/);
  if (watchMatch) {
    return `https://www.youtube.com/embed/${watchMatch[1]}`;
  }

  // Handle youtu.be short URLs
  const shortUrlMatch = url.match(/youtu\.be\/([a-zA-Z0-9_-]+)/);
  if (shortUrlMatch) {
    return `https://www.youtube.com/embed/${shortUrlMatch[1]}`;
  }

  return url;
}

export function MentorInsightsSection({
  insights,
  config,
}: MentorInsightsSectionProps) {
  const scrollContainerRef = useRef<HTMLDivElement>(null);
  const [selectedVideo, setSelectedVideo] = useState<string | null>(null);

  const scroll = (direction: "left" | "right") => {
    if (scrollContainerRef.current) {
      const scrollAmount = 400;
      const newScrollPosition =
        scrollContainerRef.current.scrollLeft +
        (direction === "left" ? -scrollAmount : scrollAmount);
      const prefersReducedMotion =
        typeof window !== "undefined" &&
        window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
      scrollContainerRef.current.scrollTo({
        left: newScrollPosition,
        behavior: prefersReducedMotion ? "auto" : "smooth",
      });
    }
  };

  const handleCardClick = (videoUrl: string) => {
    setSelectedVideo(videoUrl);
  };

  const closeModal = () => {
    setSelectedVideo(null);
  };

  const headline = config?.headline || "Learn the Mindset of Top 1% Engineers";

  return (
    <Section variant="default" padding="lg" className="bg-black relative overflow-hidden">
      <div className="absolute inset-0 bg-gradient-to-b from-gray-900 via-black to-black opacity-90"></div>

      <Container className="relative z-10">
        <ScrollReveal>
          <div className="max-w-4xl mx-auto text-center mb-16 lg:mb-20">
            <h2 className="text-3xl lg:text-5xl font-bold text-white mb-6">
              {headline.includes("Top 1%") ? (
                <>
                  {headline.split("Top 1%")[0]}
                  <span className="text-primary">Top 1%</span>
                  {headline.split("Top 1%")[1]}
                </>
              ) : (
                headline
              )}
            </h2>
            {config?.subtitle && (
              <p className="text-lg lg:text-xl text-gray-300">
                {config.subtitle}
              </p>
            )}
          </div>
        </ScrollReveal>

        <div className="relative group">
          {/* Left scroll button */}
          <button
            type="button"
            onClick={() => scroll("left")}
            className="absolute left-0 top-1/2 -translate-y-1/2 z-20 w-12 h-12 bg-black/80 backdrop-blur-sm rounded-full flex items-center justify-center text-white opacity-0 group-hover:opacity-100 focus-visible:opacity-100 transition-opacity duration-300 hover:bg-primary hover:scale-110 border border-white/20 focus:outline-none focus-visible:ring-2 focus-visible:ring-primary"
            aria-label="Scroll left"
          >
            <ChevronLeft className="w-6 h-6" />
          </button>

          {/* Scrollable container */}
          <div
            ref={scrollContainerRef}
            className="flex gap-6 overflow-x-auto pb-4 snap-x snap-mandatory scroll-smooth"
            style={{ scrollbarWidth: "none", msOverflowStyle: "none" }}
          >
            <style>{`
              div::-webkit-scrollbar {
                display: none;
              }
            `}</style>
            {insights.map((insight) => (
              <button
                type="button"
                key={insight.id}
                onClick={() => handleCardClick(insight.videoUrl)}
                aria-label={`Play insight: ${insight.title}`}
                className="flex-shrink-0 w-[280px] lg:w-[320px] snap-center cursor-pointer group/card text-left rounded-2xl focus:outline-none focus-visible:ring-2 focus-visible:ring-primary"
              >
                <div className="relative h-[500px] lg:h-[560px] rounded-2xl overflow-hidden bg-gradient-to-b from-gray-800 to-black border border-white/10 hover:border-primary/50 transition-all duration-300 hover:scale-[1.02] hover:shadow-[0_0_40px_rgba(239,68,68,0.4)]">
                  {/* Thumbnail */}
                  <img
                    src={insight.thumbnail}
                    alt={insight.title}
                    className="absolute inset-0 w-full h-full object-cover"
                  />

                  {/* Gradient overlay */}
                  <div className="absolute inset-0 bg-gradient-to-t from-black via-black/60 to-transparent"></div>

                  {/* Category badge */}
                  <div className="absolute top-6 left-6 right-6">
                    <div className="inline-block px-4 py-2 rounded-full bg-white/10 backdrop-blur-md border border-white/20">
                      <span className="text-white text-sm font-medium">
                        {insight.category}
                      </span>
                    </div>
                  </div>

                  {/* Content */}
                  <div className="absolute bottom-0 left-0 right-0 p-6">
                    <h3 className="text-2xl lg:text-3xl font-bold text-white mb-3 leading-tight">
                      {insight.title}
                    </h3>
                    <p className="text-gray-300 text-sm lg:text-base leading-relaxed">
                      {insight.description}
                    </p>
                  </div>

                  {/* Play button on hover */}
                  <div className="absolute inset-0 flex items-center justify-center opacity-0 group-hover/card:opacity-100 transition-opacity duration-300">
                    <div className="w-16 h-16 rounded-full bg-primary/90 backdrop-blur-sm flex items-center justify-center">
                      <Play className="w-8 h-8 text-white fill-white ml-1" />
                    </div>
                  </div>
                </div>
              </button>
            ))}
          </div>

          {/* Right scroll button */}
          <button
            type="button"
            onClick={() => scroll("right")}
            className="absolute right-0 top-1/2 -translate-y-1/2 z-20 w-12 h-12 bg-black/80 backdrop-blur-sm rounded-full flex items-center justify-center text-white opacity-0 group-hover:opacity-100 focus-visible:opacity-100 transition-opacity duration-300 hover:bg-primary hover:scale-110 border border-white/20 focus:outline-none focus-visible:ring-2 focus-visible:ring-primary"
            aria-label="Scroll right"
          >
            <ChevronRight className="w-6 h-6" />
          </button>
        </div>

        {/* Bottom badge */}
        <div className="mt-12 text-center">
          <div className="inline-flex items-center gap-3 px-6 py-3 bg-gradient-to-r from-white/5 to-white/10 backdrop-blur-sm rounded-full border border-white/10">
            <div className="w-2 h-2 rounded-full bg-primary animate-pulse"></div>
            <span className="text-white text-sm font-medium">
              Direct insights from industry leaders
            </span>
          </div>
        </div>
      </Container>

      {/* Video Modal */}
      <Modal
        isOpen={!!selectedVideo}
        onClose={closeModal}
        ariaLabel="Mentor insight video"
        flush
        className="max-w-[500px] bg-black border-white/10"
      >
        {selectedVideo && (
          <div className="aspect-[9/16] w-full">
            <iframe
              src={getYouTubeEmbedUrl(selectedVideo)}
              title="Mentor insight video"
              className="w-full h-full"
              allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
              allowFullScreen
            />
          </div>
        )}
      </Modal>
    </Section>
  );
}
