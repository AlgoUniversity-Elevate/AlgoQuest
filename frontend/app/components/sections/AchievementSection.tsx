// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useState } from "react";
import { Trophy, MapPin, Crown, Award, Star, Play } from "lucide-react";
import { Container, Modal, Section } from "~/components/ui";
import { ScrollReveal } from "~/components/animations";
import type { Achievement } from "~/lib/api";

// Map icon names to Lucide components
const iconMap: Record<string, React.ComponentType<{ className?: string }>> = {
  Trophy,
  MapPin,
  Crown,
  Award,
  Star,
};

interface AchievementSectionProps {
  achievements: Achievement[];
}

function AchievementCard({ achievement }: { achievement: Achievement }) {
  const [showVideoModal, setShowVideoModal] = useState(false);

  return (
    <>
      <div className="bg-gradient-to-br from-black via-surface-1 to-black border border-primary/30 rounded-3xl p-8 lg:p-12 shadow-[0_0_50px_rgba(139,92,246,0.2)]">
        <div className="grid lg:grid-cols-5 gap-8 lg:gap-12 items-center">
          <div className="lg:col-span-3 space-y-6">
            {/* Badge */}
            <div className="inline-block">
              <div className="bg-gradient-to-r from-yellow-400 to-yellow-500 text-black px-4 py-1.5 rounded-full text-xs lg:text-sm font-bold tracking-wide">
                {achievement.badgeText}
              </div>
            </div>

            {/* Content */}
            <div className="space-y-4">
              <h2 className="text-3xl lg:text-5xl font-bold text-foreground leading-tight">
                {achievement.title}
              </h2>
              <p className="text-xl lg:text-2xl text-foreground font-semibold">
                {achievement.subtitle}
              </p>
              <p className="text-muted text-base lg:text-lg leading-relaxed">
                {achievement.description}
              </p>
            </div>

            {/* Highlights */}
            {achievement.highlights.length > 0 && (
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-4">
                {achievement.highlights.map((highlight, index) => {
                  const IconComponent = iconMap[highlight.icon] || Trophy;
                  return (
                    <div key={index} className="flex items-center gap-3">
                      <div className="flex-shrink-0 w-10 h-10 rounded-full bg-yellow-500/20 flex items-center justify-center">
                        <IconComponent className="w-5 h-5 text-yellow-400" />
                      </div>
                      <span className="text-foreground font-semibold text-sm lg:text-base">
                        {highlight.text}
                      </span>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          {/* Video Thumbnail */}
          {achievement.videoThumbnail && (
            <div className="lg:col-span-2">
              <button
                type="button"
                className="relative w-full rounded-2xl overflow-hidden bg-black/50 aspect-video shadow-[0_0_30px_rgba(139,92,246,0.3)] cursor-pointer group focus:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                onClick={() => setShowVideoModal(true)}
                aria-label={`Play video: ${achievement.title}`}
              >
                <img
                  src={achievement.videoThumbnail}
                  alt={achievement.title}
                  className="w-full h-full object-cover"
                />
                <span className="absolute inset-0 bg-black/40 flex items-center justify-center group-hover:bg-black/50 transition-colors" aria-hidden="true">
                  <span className="w-16 h-16 lg:w-20 lg:h-20 rounded-full bg-gradient-to-r from-primary to-purple-500 flex items-center justify-center group-hover:scale-110 transition-transform duration-300 shadow-[0_0_30px_rgba(139,92,246,0.6)]">
                    <Play className="w-8 h-8 lg:w-10 lg:h-10 text-white fill-white ml-1" />
                  </span>
                </span>
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Video Modal */}
      {achievement.videoUrl && (
        <Modal
          isOpen={showVideoModal}
          onClose={() => setShowVideoModal(false)}
          ariaLabel={achievement.title}
          flush
          className="max-w-5xl bg-black border-white/10"
        >
          <div className="aspect-video w-full">
            <iframe
              width="100%"
              height="100%"
              src={`${achievement.videoUrl}?autoplay=1&rel=0`}
              title={achievement.title}
              frameBorder="0"
              allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
              allowFullScreen
              className="w-full h-full rounded-xl"
            />
          </div>
        </Modal>
      )}
    </>
  );
}

export function AchievementSection({ achievements }: AchievementSectionProps) {
  if (!achievements || achievements.length === 0) return null;

  return (
    <Section variant="default" padding="lg">
      <Container>
        <div className="space-y-8">
          {achievements.map((achievement, index) => (
            <ScrollReveal key={index}>
              <AchievementCard achievement={achievement} />
            </ScrollReveal>
          ))}
        </div>
      </Container>
    </Section>
  );
}
