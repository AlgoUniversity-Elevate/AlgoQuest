// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useState } from "react";
import { motion, AnimatePresence } from "motion/react";
import { Star, Play, Quote, ExternalLink } from "lucide-react";
import { cn } from "~/lib/utils";
import { Button, Modal } from "~/components/ui";

export interface Testimonial {
  id: number;
  name: string;
  role: string;
  company: string;
  previousRole?: string;
  image: string;
  content: string;
  rating: number;
  salaryBefore?: string;
  salaryAfter?: string;
  videoUrl?: string;
  linkedinUrl?: string;
  twitterUrl?: string;
  featured?: boolean;
  type?: "text" | "video" | "salary" | "tweet";
}

interface TestimonialWallProps {
  testimonials: Testimonial[];
  title?: string;
  subtitle?: string;
  showFilters?: boolean;
}

type FilterType = "all" | "freshers" | "experienced" | "career-switch";

export function TestimonialWall({
  testimonials,
  title = "Success Stories",
  subtitle = "Join thousands who transformed their careers",
  showFilters = true,
}: TestimonialWallProps) {
  const [activeFilter, setActiveFilter] = useState<FilterType>("all");
  const [selectedTestimonial, setSelectedTestimonial] = useState<Testimonial | null>(null);
  const [showAll, setShowAll] = useState(false);

  const filters: { id: FilterType; label: string }[] = [
    { id: "all", label: "All Stories" },
    { id: "freshers", label: "Freshers" },
    { id: "experienced", label: "Experienced" },
    { id: "career-switch", label: "Career Switch" },
  ];

  // Filter testimonials based on active filter
  const filteredTestimonials = testimonials.filter((t) => {
    if (activeFilter === "all") return true;
    if (activeFilter === "freshers") return t.previousRole?.toLowerCase().includes("fresher");
    if (activeFilter === "experienced") return t.previousRole?.toLowerCase().includes("sde");
    if (activeFilter === "career-switch") return t.previousRole?.toLowerCase().includes("tcs") || t.previousRole?.toLowerCase().includes("infosys");
    return true;
  });

  // Show only featured by default, all when toggled
  const featuredTestimonials = filteredTestimonials.filter((t) => t.featured);
  const visibleTestimonials = showAll ? filteredTestimonials : featuredTestimonials;
  const hasMoreToShow = filteredTestimonials.length > featuredTestimonials.length;

  return (
    <section className="py-20 bg-background">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="text-center mb-12">
          <h2 className="text-3xl md:text-4xl font-bold mb-4 text-foreground">{title}</h2>
          <p className="text-muted max-w-2xl mx-auto">{subtitle}</p>
        </div>

        {/* Filters */}
        {showFilters && (
          <div className="flex flex-wrap justify-center gap-2 mb-12">
            {filters.map((filter) => (
              <button
                key={filter.id}
                onClick={() => setActiveFilter(filter.id)}
                className={cn(
                  "px-4 py-2 rounded-full text-sm font-medium transition-all",
                  activeFilter === filter.id
                    ? "bg-primary text-primary-foreground"
                    : "bg-surface-2 text-muted hover:text-foreground hover:bg-surface-3"
                )}
              >
                {filter.label}
              </button>
            ))}
          </div>
        )}

        {/* Grid Layout */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          <AnimatePresence mode="popLayout">
            {visibleTestimonials.map((testimonial, index) => (
              <motion.div
                key={testimonial.id}
                layout
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -20 }}
                transition={{ duration: 0.3, delay: index * 0.05 }}
              >
                <TestimonialCard
                  testimonial={testimonial}
                  onClick={() => setSelectedTestimonial(testimonial)}
                />
              </motion.div>
            ))}
          </AnimatePresence>
        </div>

        {/* Show All / Show Less Toggle */}
        {hasMoreToShow && (
          <div className="text-center mt-12">
            <Button
              variant="outline"
              onClick={() => setShowAll(!showAll)}
            >
              {showAll ? "Show Featured Only" : `Show All ${filteredTestimonials.length} Stories`}
            </Button>
          </div>
        )}

        {/* Modal */}
        <TestimonialModal
          testimonial={selectedTestimonial}
          onClose={() => setSelectedTestimonial(null)}
        />
      </div>
    </section>
  );
}

function TestimonialCard({
  testimonial,
  onClick,
}: {
  testimonial: Testimonial;
  onClick: () => void;
}) {
  const hasVideo = !!testimonial.videoUrl;
  const hasSalary = testimonial.salaryBefore && testimonial.salaryAfter;

  return (
    <motion.div
      whileHover={{ y: -4 }}
      className={cn(
        "bg-card border border-border rounded-2xl p-6 cursor-pointer transition-all hover:shadow-lg hover:shadow-primary/5",
        testimonial.featured && "shadow-md shadow-primary/10 border-primary/20"
      )}
      onClick={onClick}
    >
      {/* Video overlay */}
      {hasVideo && (
        <div className="relative mb-4 rounded-xl overflow-hidden aspect-video bg-surface-2">
          <img
            src={testimonial.image}
            alt={testimonial.name}
            className="w-full h-full object-cover"
          />
          <div className="absolute inset-0 bg-black/40 flex items-center justify-center">
            <div className="w-14 h-14 bg-primary rounded-full flex items-center justify-center">
              <Play className="w-6 h-6 text-white ml-1" fill="white" />
            </div>
          </div>
        </div>
      )}

      {/* Salary reveal */}
      {hasSalary && (
        <div className="bg-gradient-to-r from-primary/20 to-success/20 rounded-xl p-4 mb-4">
          <div className="flex items-center justify-between">
            <div className="text-center">
              <p className="text-xs text-muted mb-1">Before</p>
              <p className="text-lg font-bold text-muted line-through">{testimonial.salaryBefore}</p>
            </div>
            <div className="text-2xl">→</div>
            <div className="text-center">
              <p className="text-xs text-muted mb-1">After</p>
              <p className="text-lg font-bold text-success">{testimonial.salaryAfter}</p>
            </div>
          </div>
        </div>
      )}

      {/* Quote */}
      <div className="relative">
        <Quote className="absolute -top-2 -left-2 w-8 h-8 text-primary/20" />
        <p className="text-muted text-sm leading-relaxed pl-4">
          "{testimonial.content.length > 200
            ? `${testimonial.content.slice(0, 200)}...`
            : testimonial.content}"
        </p>
      </div>

      {/* Author */}
      <div className="flex items-center gap-3 mt-4 pt-4 border-t border-border">
        {!hasVideo && (
          <img
            src={testimonial.image}
            alt={testimonial.name}
            className="w-10 h-10 rounded-full bg-surface-2"
          />
        )}
        <div className="flex-1">
          <p className="font-semibold text-foreground text-sm">{testimonial.name}</p>
          <p className="text-xs text-muted">
            {testimonial.role} at {testimonial.company}
          </p>
        </div>
        {/* Rating */}
        <div className="flex items-center gap-0.5">
          {[...Array(5)].map((_, i) => (
            <Star
              key={i}
              className={cn(
                "w-3 h-3",
                i < testimonial.rating ? "text-yellow-500 fill-yellow-500" : "text-muted"
              )}
            />
          ))}
        </div>
      </div>

      {/* Previous role badge */}
      {testimonial.previousRole && (
        <div className="mt-3">
          <span className="text-xs bg-surface-2 text-muted px-2 py-1 rounded-full">
            Previously: {testimonial.previousRole}
          </span>
        </div>
      )}
    </motion.div>
  );
}

function TestimonialModal({
  testimonial,
  onClose,
}: {
  testimonial: Testimonial | null;
  onClose: () => void;
}) {
  return (
    <Modal
      isOpen={!!testimonial}
      onClose={onClose}
      ariaLabel={testimonial ? `Testimonial from ${testimonial.name}` : "Testimonial"}
      flush
      className="max-w-2xl bg-card"
    >
      {testimonial && (
        <>
          {/* Video */}
          {testimonial.videoUrl && (
            <div className="aspect-video bg-surface-2">
              <iframe
                src={testimonial.videoUrl}
                title={`Testimonial video from ${testimonial.name}`}
                className="w-full h-full"
                allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                allowFullScreen
              />
            </div>
          )}

          <div className="p-6">
            {/* Salary transformation */}
            {testimonial.salaryBefore && testimonial.salaryAfter && (
              <div className="bg-gradient-to-r from-primary/20 to-success/20 rounded-xl p-6 mb-6">
                <h3 className="text-sm font-medium text-muted mb-4 text-center">
                  Salary Transformation
                </h3>
                <div className="flex items-center justify-center gap-8">
                  <div className="text-center">
                    <p className="text-sm text-muted mb-1">Before</p>
                    <p className="text-2xl font-bold text-muted line-through">
                      {testimonial.salaryBefore}
                    </p>
                  </div>
                  <div className="text-3xl text-primary" aria-hidden="true">→</div>
                  <div className="text-center">
                    <p className="text-sm text-muted mb-1">After</p>
                    <p className="text-2xl font-bold text-success">
                      {testimonial.salaryAfter}
                    </p>
                  </div>
                </div>
              </div>
            )}

            {/* Content */}
            <div className="mb-6">
              <Quote className="w-10 h-10 text-primary/30 mb-4" aria-hidden="true" />
              <p className="text-foreground leading-relaxed">{testimonial.content}</p>
            </div>

            {/* Author */}
            <div className="flex items-center gap-4 pt-6 border-t border-border">
              <img
                src={testimonial.image}
                alt={testimonial.name}
                className="w-14 h-14 rounded-full bg-surface-2"
              />
              <div className="flex-1">
                <p className="font-semibold text-foreground">{testimonial.name}</p>
                <p className="text-sm text-muted">
                  {testimonial.role} at {testimonial.company}
                </p>
                {testimonial.previousRole && (
                  <p className="text-xs text-muted mt-1">
                    Previously: {testimonial.previousRole}
                  </p>
                )}
              </div>
              <div className="flex gap-2">
                {testimonial.linkedinUrl && (
                  <a
                    href={testimonial.linkedinUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    aria-label={`View ${testimonial.name}'s LinkedIn profile`}
                    className="w-10 h-10 bg-surface-2 rounded-full flex items-center justify-center text-muted hover:text-foreground transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                  >
                    <ExternalLink className="w-4 h-4" aria-hidden="true" />
                  </a>
                )}
              </div>
            </div>
          </div>
        </>
      )}
    </Modal>
  );
}
