// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useRef } from "react";
import { motion, useInView } from "motion/react";
import { Linkedin, BarChart, Star, GraduationCap, Sparkles, Trophy, Code, Briefcase } from "lucide-react";
import type { Instructor } from "~/lib/api";

// Icon mapping for dynamic badge icons
const iconMap: Record<string, React.ReactNode> = {
  BarChart: <BarChart className="w-3 h-3" />,
  Star: <Star className="w-3 h-3" />,
  GraduationCap: <GraduationCap className="w-3 h-3" />,
  Sparkles: <Sparkles className="w-3 h-3" />,
  Trophy: <Trophy className="w-3 h-3" />,
  Code: <Code className="w-3 h-3" />,
  Briefcase: <Briefcase className="w-3 h-3" />,
};

interface InstructorSectionProps {
  instructors: Instructor[];
  title?: string;
  subtitle?: string;
}

export function InstructorSection({
  instructors,
  subtitle = "Learn from industry veterans who have built systems at the world's top companies",
}: InstructorSectionProps) {
  const ref = useRef<HTMLDivElement>(null);
  const isInView = useInView(ref, { once: true, margin: "-100px" });

  const mentors = instructors;

  return (
    <section ref={ref} className="py-20 bg-[#020617]">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={isInView ? { opacity: 1, y: 0 } : {}}
          transition={{ duration: 0.5 }}
          className="text-center mb-16"
        >
          <h2 className="text-4xl md:text-5xl font-bold text-white">
            Meet your{" "}
            <span className="bg-gradient-to-r from-pink-500 via-purple-500 to-blue-500 bg-clip-text text-transparent">
              Mentors
            </span>
          </h2>
          {subtitle && (
            <p className="text-slate-400 max-w-2xl mx-auto mt-4">{subtitle}</p>
          )}
        </motion.div>

        {/* Mentors Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5 md:gap-6">
          {mentors.map((mentor, index) => (
            <motion.div
              key={index}
              initial={{ opacity: 0, y: 30 }}
              animate={isInView ? { opacity: 1, y: 0 } : {}}
              transition={{ duration: 0.5, delay: index * 0.1 }}
            >
              <MentorCard mentor={mentor} />
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}

function MentorCard({ mentor }: { mentor: Instructor }) {
  const logoErrorHandler = (logoName: string) => (e: React.SyntheticEvent<HTMLImageElement>) => {
    const target = e.target as HTMLImageElement;
    target.style.display = 'none';
    const parent = target.parentElement;
    if (parent) {
      parent.innerHTML = `<span class="text-gray-800 text-xs font-bold px-2">${logoName}</span>`;
    }
  };

  const avatarErrorHandler = (e: React.SyntheticEvent<HTMLImageElement>) => {
    const target = e.target as HTMLImageElement;
    target.src = `https://ui-avatars.com/api/?name=${encodeURIComponent(mentor.name)}&size=240&background=6366f1&color=fff&bold=true`;
  };

  return (
    <div className="relative overflow-hidden bg-[#0F172A] border border-white/10 rounded-2xl shadow-lg hover:border-primary/50 transition-all duration-300 hover:shadow-[0_0_30px_rgba(168,85,247,0.2)]">
      {/* Mobile Layout */}
      <div className="md:hidden p-5">
        {/* Avatar + Name row */}
        <div className="flex items-start gap-3 mb-4">
          <img
            src={mentor.image}
            alt={mentor.name}
            className="w-16 h-20 object-cover object-top rounded-xl flex-shrink-0"
            onError={avatarErrorHandler}
          />
          <div className="flex-1 min-w-0">
            <h3 className="text-lg font-bold bg-gradient-to-r from-pink-500 to-purple-500 bg-clip-text text-transparent mb-0.5 leading-tight">
              {mentor.name}
            </h3>
            <p className="text-blue-400 font-semibold text-xs">{mentor.role}</p>
          </div>
        </div>

        {/* Achievement Badges */}
        <div className="flex flex-wrap gap-1.5 mb-2">
          {mentor.achievementBadges.map((badge, i) => (
            <span key={i} className="inline-flex items-center gap-1 bg-yellow-200 text-yellow-900 px-2 py-1 rounded text-xs font-bold">
              {iconMap[badge.icon] || <Star className="w-3 h-3" />}
              {badge.text}
            </span>
          ))}
        </div>

        {/* Experience Logos */}
        <div className="flex flex-wrap gap-1.5 mb-3">
          {mentor.experienceLogos.map((logo, i) => (
            <div key={i} className="bg-white p-1.5 rounded h-7 flex items-center justify-center">
              <img src={logo.url} alt={logo.name} className="h-4 w-auto object-contain" onError={logoErrorHandler(logo.name)} />
            </div>
          ))}
        </div>

        {/* Bio */}
        <p className="text-slate-400 text-sm mb-3 leading-relaxed">{mentor.bio}</p>

        {/* LinkedIn */}
        {mentor.linkedinUrl && (
          <a href={mentor.linkedinUrl} target="_blank" rel="noopener noreferrer"
            className="inline-flex items-center gap-2 bg-blue-600 hover:bg-blue-700 text-white font-semibold px-4 py-2 rounded-lg transition-colors text-sm">
            <Linkedin className="w-4 h-4" />
            LinkedIn
          </a>
        )}
      </div>

      {/* Desktop Layout */}
      <div className="hidden md:flex flex-row items-start justify-between min-h-[280px] p-6">
        {/* Content - Left Side */}
        <div className="flex flex-col w-[65%] z-20 relative">
          <h3 className="text-xl font-bold bg-gradient-to-r from-pink-500 to-purple-500 bg-clip-text text-transparent mb-1">
            {mentor.name}
          </h3>
          <p className="text-blue-400 font-semibold text-sm mb-3">{mentor.role}</p>

          <div className="flex flex-wrap gap-2 mb-3">
            {mentor.achievementBadges.map((badge, i) => (
              <span key={i} className="inline-flex items-center gap-1 bg-yellow-200 text-yellow-900 px-2 py-1 rounded text-xs font-bold">
                {iconMap[badge.icon] || <Star className="w-3 h-3" />}
                {badge.text}
              </span>
            ))}
          </div>

          <div className="flex flex-wrap gap-2 mb-3">
            {mentor.experienceLogos.map((logo, i) => (
              <div key={i} className="bg-white p-1.5 rounded h-8 flex items-center justify-center">
                <img src={logo.url} alt={logo.name} className="h-5 w-auto object-contain" onError={logoErrorHandler(logo.name)} />
              </div>
            ))}
          </div>

          <p className="text-slate-400 text-sm mb-4 leading-relaxed">{mentor.bio}</p>

          {mentor.linkedinUrl && (
            <a href={mentor.linkedinUrl} target="_blank" rel="noopener noreferrer"
              className="inline-flex items-center gap-2 bg-blue-600 hover:bg-blue-700 text-white font-semibold px-4 py-2 rounded-lg transition-colors w-fit mt-auto">
              <Linkedin className="w-4 h-4" />
              LinkedIn
            </a>
          )}
        </div>

        {/* Avatar - Right Side (Absolute positioned) */}
        <div className="absolute bottom-0 right-0 h-[240px] w-auto z-10 pointer-events-none">
          <img src={mentor.image} alt={mentor.name} className="h-full w-auto object-contain" onError={avatarErrorHandler} />
        </div>
      </div>
    </div>
  );
}
