// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useState, useEffect } from "react";
import { useLoaderData, Link } from "react-router";
import { api, type Cohort } from "~/lib/api";
import { useAuth } from "~/lib/auth";
import { Footer, Navbar } from "~/components/layout";
import {
  EditorialHero,
  StatsStrip,
  ChoosePathSection,
  VideoSection,
  LearningJourneySection,
  FormatSection,
  TestimonialsCarousel,
  FAQSection,
} from "~/components/sections";
import { Container, Section, Button, Card, CardContent } from "~/components/ui";
import { ScrollReveal, StaggerContainer, StaggerItem } from "~/components/animations";
import { ArrowRight, Clock, CheckCircle2, Users, BookOpen, Zap } from "lucide-react";
import { cn } from "~/lib/utils";

export async function loader() {
  const [cohortsResponse, content] = await Promise.all([
    api.getCohorts().catch(() => ({ cohorts: [] })),
    api.getLandingPageContent().catch(() => null),
  ]);
  return { cohorts: cohortsResponse.cohorts, content };
}

export function meta() {
  const title = "AlgoQuest | AlgoUniversity";
  const description =
    "Join our cohort programs to master AI Engineering, System Design, and AI Development. Build production-ready applications & systems with live mentorship.";
  const image = "/android-chrome-512x512.png";

  return [
    { title },
    { name: "description", content: description },
    { property: "og:title", content: title },
    { property: "og:description", content: description },
    { property: "og:image", content: image },
    { name: "twitter:title", content: title },
    { name: "twitter:description", content: description },
    { name: "twitter:image", content: image },
  ];
}

const HOME_NAV_LINKS = [
  { label: "Programs", href: "#programs" },
  { label: "How it works", href: "#how-it-works" },
  { label: "Learning model", href: "#learning-model" },
  { label: "FAQ", href: "#faq" },
];

export default function Home() {
  const { cohorts: allCohorts, content } = useLoaderData<typeof loader>();
  const { isAuthenticated, isLoading: authLoading } = useAuth();

  // Client-side enrolled cohorts
  const [enrolledCohorts, setEnrolledCohorts] = useState<Cohort[]>([]);
  const [enrollmentsLoaded, setEnrollmentsLoaded] = useState(false);

  useEffect(() => {
    if (authLoading) return;

    if (!isAuthenticated) {
      setEnrolledCohorts([]);
      setEnrollmentsLoaded(true);
      return;
    }

    api
      .getEnrollments()
      .then(({ enrollments }) => {
        const activeSlugs = new Set(
          enrollments.filter((e) => e.status === "active").map((e) => e.cohortSlug)
        );
        setEnrolledCohorts(allCohorts.filter((c) => activeSlugs.has(c.slug)));
      })
      .catch(() => setEnrolledCohorts([]))
      .finally(() => setEnrollmentsLoaded(true));
  }, [isAuthenticated, authLoading, allCohorts]);

  return (
    <div className="min-h-screen bg-background text-foreground transition-colors duration-200">

      {/* 1. Navbar / Header */}
      <Navbar showPromoBanner navLinks={HOME_NAV_LINKS} />

      {/* 3. Hero */}
      <EditorialHero stats={content?.stats} />

      {/* 4. Stats strip */}
      <StatsStrip stats={content?.stats} />

      {/* 5. Choose your path */}
      <ChoosePathSection />

      {/* 6. Video section */}
      <VideoSection />

      {/* 7. Learning journey */}
      <LearningJourneySection />

      {/* 8. Format section */}
      <FormatSection />

      {/* 9. Testimonials carousel */}
      <TestimonialsCarousel />

      {/* 10. FAQ */}
      <FAQSection />

      {/* ── Dynamic sections for authenticated users ─────────────────────── */}

      {/* Enrolled Programs */}
      {enrollmentsLoaded && enrolledCohorts.length > 0 && (
        <Section id="cohorts" variant="muted" padding="md">
          <Container>
            <ScrollReveal>
              <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4 mb-10">
                <div>
                  <div className="inline-flex items-center gap-2 bg-primary/10 border border-primary/20 rounded-full px-3 py-1 mb-3">
                    <Zap className="w-3 h-3 text-primary" />
                    <span className="text-xs font-semibold text-primary uppercase tracking-wider">Your Programs</span>
                  </div>
                  <h2 className="text-2xl sm:text-3xl font-bold text-foreground">
                    Continue Learning
                  </h2>
                  <p className="text-muted text-sm mt-1">
                    {enrolledCohorts.length === 1
                      ? "You're enrolled in 1 program"
                      : `You're enrolled in ${enrolledCohorts.length} programs`}
                  </p>
                </div>
                <Link to="/dashboard">
                  <Button variant="ghost" size="sm" className="gap-1.5 text-muted hover:text-foreground">
                    View Dashboard
                    <ArrowRight className="w-3.5 h-3.5" />
                  </Button>
                </Link>
              </div>
            </ScrollReveal>

            <StaggerContainer
              className={cn(
                "grid gap-4",
                enrolledCohorts.length === 1 && "max-w-lg",
                enrolledCohorts.length === 2 && "sm:grid-cols-2 max-w-3xl",
                enrolledCohorts.length >= 3 && "sm:grid-cols-2 lg:grid-cols-3"
              )}
            >
              {enrolledCohorts.map((cohort) => (
                <StaggerItem key={cohort.id}>
                  <EnrolledCohortCard cohort={cohort} />
                </StaggerItem>
              ))}
            </StaggerContainer>
          </Container>
        </Section>
      )}

      {/* 12. Footer */}
      <Footer contact={content?.contact} />
    </div>
  );
}

// ─── Enrolled Cohort Card ────────────────────────────────────────────────────

function EnrolledCohortCard({ cohort }: { cohort: Cohort }) {
  return (
    <Card className="group relative h-full overflow-hidden transition-all duration-300 hover:border-primary/30 hover:shadow-lg hover:shadow-primary/5">
      <div className="absolute top-0 left-0 right-0 h-[2px] bg-gradient-to-r from-primary/60 via-primary to-primary/60 opacity-0 group-hover:opacity-100 transition-opacity duration-300" />

      <CardContent className="p-5">
        <div className="flex items-start justify-between gap-3 mb-4">
          <div className="flex items-center gap-3 min-w-0">
            <div className="w-9 h-9 rounded-lg bg-primary/10 border border-primary/20 flex items-center justify-center flex-shrink-0">
              <BookOpen className="w-4 h-4 text-primary" />
            </div>
            <div className="min-w-0">
              <h3 className="font-bold text-foreground text-base leading-tight truncate">{cohort.name}</h3>
              <div className="flex items-center gap-2 mt-0.5">
                <span className="flex items-center gap-1 text-xs text-muted">
                  <Clock className="w-3 h-3" />
                  {cohort.duration}
                </span>
              </div>
            </div>
          </div>
          <span className="flex items-center gap-1 text-xs font-medium text-green-400 bg-green-500/10 border border-green-500/20 px-2.5 py-1 rounded-full flex-shrink-0">
            <CheckCircle2 className="w-3 h-3" />
            Enrolled
          </span>
        </div>

        <p className="text-muted text-sm leading-relaxed mb-4 line-clamp-2">{cohort.description}</p>

        <div className="flex items-center gap-3 mb-4 text-xs text-muted">
          <span className="flex items-center gap-1">
            <Users className="w-3.5 h-3.5" />
            {cohort.enrolledCount.toLocaleString()}+ peers
          </span>
        </div>

        <Link to="/dashboard">
          <Button variant="outline" className="w-full group/btn text-sm py-2.5">
            Explore Program
            <ArrowRight className="w-3.5 h-3.5 transition-transform group-hover/btn:translate-x-1" />
          </Button>
        </Link>
      </CardContent>
    </Card>
  );
}
