import { useState, useEffect } from "react";
import { Link, useLoaderData } from "react-router";
import { api, type Cohort, type PricingPlan, type Enrollment, type Instructor, type Testimonial, type FAQ, type PainPoint, type Transformation, type Achievement, type LandingPageContent } from "~/lib/api";
import { useAuth } from "~/lib/auth";
import { useTheme } from "~/lib/theme";
import { AuthModal, UserMenu } from "~/components/auth";
import { ArrowLeft, Check, X, Loader2, CheckCircle, XCircle, Clock, Users, Calendar, TrendingUp, Star, Play, Sun, Moon } from "lucide-react";
import { Container, Section, Button, Badge } from "~/components/ui";
import { ScrollReveal, StaggerContainer, StaggerItem } from "~/components/animations";
import { InstructorSection } from "~/components/vsl/InstructorSection";
import { TestimonialWall } from "~/components/vsl/TestimonialWall";
import { FloatingCTA, FloatingCTADesktop } from "~/components/vsl/FloatingCTA";
import { LogoMarquee } from "~/components/vsl/LogoMarquee";
import { SocialProofBar } from "~/components/vsl/SocialProofBar";
import { FAQSection, StatsSection, AchievementSection, WhyDifferentSection, EverythingYouNeedSection, MentorInsightsSection } from "~/components/sections";
import { ProblemSection } from "~/components/sections/ProblemSection";
import { TransformationSection } from "~/components/sections/TransformationSection";
import { Footer } from "~/components/layout";
import { ScrollToTop } from "~/components/ScrollToTop";
import { cn } from "~/lib/utils";

// Default content for cohorts without backend data
// These will be used as fallbacks when the API doesn't return cohort-specific content

const DEFAULT_MENTORS: Instructor[] = [
  {
    name: "Nipun Mittal",
    role: "Staff ML Engineer @ Google",
    bio: "10+ years building ML systems at scale. Led teams at Google Brain working on LLMs and recommendation systems.",
    image: "/mentors/nipun.png",
    achievementBadges: [
      { icon: "Trophy", text: "Google L7" },
      { icon: "Star", text: "50+ Papers" },
    ],
    experienceLogos: [
      { name: "Google", url: "https://www.google.com/images/branding/googlelogo/2x/googlelogo_color_272x92dp.png" },
    ],
    linkedinUrl: "https://linkedin.com/in/nipunmittal",
  },
];

const DEFAULT_TESTIMONIALS: Testimonial[] = [
  {
    id: 100,
    name: "Alumni",
    role: "Software Engineer",
    company: "FAANG",
    image: "https://randomuser.me/api/portraits/men/32.jpg",
    content: "This program transformed my career. The mentorship and curriculum are world-class.",
    rating: 5,
    featured: true,
    type: "text",
  },
];

const DEFAULT_FAQS: FAQ[] = [
  {
    question: "What is the time commitment required?",
    answer: "Our cohort programs require approximately 10-15 hours per week. This includes live sessions, self-paced learning, and project work.",
  },
  {
    question: "Is there a refund policy?",
    answer: "Yes, we offer a 7-day no-questions-asked refund policy. If you're not satisfied within the first week, you can request a full refund.",
  },
  {
    question: "What kind of support do I get?",
    answer: "You'll have access to industry mentors, teaching assistants, and a peer community. We offer 1-on-1 mentorship sessions, code reviews, and career guidance.",
  },
  {
    question: "Will I get a certificate?",
    answer: "Yes, you'll receive a verified certificate upon successful completion of the cohort that you can share on LinkedIn and with employers.",
  },
];

const DEFAULT_PAIN_POINTS: PainPoint[] = [
  {
    iconName: "Frown",
    title: "Stuck in tutorial hell",
    description: "Watching 100+ hours but can't build anything real",
  },
  {
    iconName: "XCircle",
    title: "Rejected in interviews",
    description: "Applied to 50+ companies, rejected from all",
  },
  {
    iconName: "RefreshCw",
    title: "Building CRUD apps",
    description: "While others build systems serving millions",
  },
  {
    iconName: "Compass",
    title: "No mentor or guidance",
    description: "Learning alone without feedback or direction",
  },
];

const DEFAULT_TRANSFORMATIONS: Transformation[] = [
  { before: "Watching tutorials", after: "Building production systems" },
  { before: "Applying to 100 jobs", after: "Getting referrals from alumni" },
  { before: "₹6-12 LPA salary", after: "₹25-50+ LPA salary" },
  { before: "Imposter syndrome", after: "Confident engineer" },
];

export function meta({ data }: { data: { cohort: Cohort } | undefined }) {
  const cohort = data?.cohort;
  return [
    { title: cohort ? `${cohort.name} - AlgoUniversity` : "Cohort - AlgoUniversity" },
    { name: "description", content: cohort?.description || "Join our cohort program" },
  ];
}

// Fetch cohort details, pricing plans, and landing page content from API
export async function loader({ params }: { params: { slug: string } }) {
  try {
    const [cohortResponse, landingContent] = await Promise.all([
      api.getCohortBySlug(params.slug),
      api.getLandingPageContent(),
    ]);
    return {
      cohort: cohortResponse.cohort,
      pricingPlans: cohortResponse.pricingPlans,
      landingContent,
    };
  } catch (error) {
    throw new Response("Cohort not found", { status: 404 });
  }
}

export default function CohortPage() {
  const { cohort, pricingPlans, landingContent } = useLoaderData<typeof loader>();
  const { user, isAuthenticated, isLoading: authLoading } = useAuth();
  const { colorMode, toggleColorMode } = useTheme();
  const [selectedPlan, setSelectedPlan] = useState(pricingPlans?.[0]?.id ?? "");
  const [showPaymentModal, setShowPaymentModal] = useState(false);
  const [showAuthModal, setShowAuthModal] = useState(false);
  const [pendingEnroll, setPendingEnroll] = useState(false);
  const [showHeaderCTA, setShowHeaderCTA] = useState(false);
  const [enrollment, setEnrollment] = useState<Enrollment | null>(null);
  const [isCheckingEnrollment, setIsCheckingEnrollment] = useState(false);

  const selectedPlanData = pricingPlans.find(p => p.id === selectedPlan)!;
  const isEnrolled = !!enrollment;

  // Get cohort-specific content from API, falling back to defaults
  const mentors = cohort?.mentors ?? DEFAULT_MENTORS;
  const testimonials = cohort?.testimonials ?? DEFAULT_TESTIMONIALS;
  const faqs = cohort?.faqs ?? DEFAULT_FAQS;
  const painPoints = cohort?.painPoints ?? DEFAULT_PAIN_POINTS;
  const transformations = cohort?.transformations ?? DEFAULT_TRANSFORMATIONS;
  const achievements = cohort?.achievements ?? [];

  // Check enrollment status when authenticated
  useEffect(() => {
    const checkEnrollment = async () => {
      if (!cohort) return;

      setIsCheckingEnrollment(true);
      try {
        const result = await api.checkEnrollment(cohort.id);
        if (result.enrolled && result.enrollment) {
          setEnrollment(result.enrollment);
        } else {
          setEnrollment(null);
        }
      } catch (error) {
        console.error("Failed to check enrollment:", error);
        setEnrollment(null);
      } finally {
        setIsCheckingEnrollment(false);
      }
    };

    // Check enrollment when auth state changes or on mount
    if (!authLoading) {
      checkEnrollment();
    }
  }, [cohort, isAuthenticated, authLoading]);

  // Show CTA in header after scrolling past hero
  useEffect(() => {
    const handleScroll = () => {
      const heroHeight = 600; // Approximate hero height
      setShowHeaderCTA(window.scrollY > heroHeight);
    };

    window.addEventListener("scroll", handleScroll, { passive: true });
    return () => window.removeEventListener("scroll", handleScroll);
  }, []);

  // Handle enroll click - always show payment modal first (breakdown view)
  const handleEnrollClick = () => {
    setShowPaymentModal(true);
  };

  // Handle auth requirement from payment modal
  const handleAuthRequired = () => {
    setPendingEnroll(true);
    setShowAuthModal(true);
  };

  // After successful auth, if user was in payment flow, keep modal open
  useEffect(() => {
    if (isAuthenticated && pendingEnroll) {
      setPendingEnroll(false);
      // Payment modal stays open, user can now proceed
    }
  }, [isAuthenticated, pendingEnroll]);

  if (!cohort) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="text-center">
          <h1 className="text-4xl font-bold mb-4 text-foreground">Cohort Not Found</h1>
          <Link to="/" className="text-primary hover:underline">
            Go back home
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background">
      {/* Floating CTAs - only show when not enrolled */}
      {!isEnrolled && (
        <>
          <FloatingCTA
            ctaText="View Pricing"
            ctaHref="#pricing"
          />
          <FloatingCTADesktop
            ctaText="View Pricing"
            ctaHref="#pricing"
          />
        </>
      )}

      {/* Header */}
      <header className="bg-zinc-900/90 backdrop-blur-sm border-b border-zinc-800 sticky top-0 z-40">
        <Container>
          <div className="force-dark flex justify-between items-center h-16">
            <Link to="/" className="flex items-center gap-2 text-muted hover:text-foreground transition">
              <ArrowLeft className="w-5 h-5" />
              <span className="hidden sm:inline">Back to Cohorts</span>
            </Link>
            <Link to="/">
              <img src="/AlgoU_yc_white.png" alt="AlgoUniversity" className="h-8 sm:h-10" />
            </Link>
            {/* Right side: theme toggle + Auth + CTA */}
            <div className="flex items-center gap-3">
              <button
                onClick={toggleColorMode}
                aria-label="Toggle color mode"
                className="w-8 h-8 flex items-center justify-center rounded-lg text-muted hover:text-foreground hover:bg-surface-2 transition-colors"
              >
                {colorMode === "dark" ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
              </button>
              {/* Dashboard button - only shows for enrolled users after scrolling */}
              {isEnrolled && (
                <div className={cn(
                  "transition-all duration-300",
                  showHeaderCTA ? "opacity-100 translate-x-0" : "opacity-0 translate-x-4 pointer-events-none"
                )}>
                  <Link to="/dashboard">
                    <Button size="sm" variant="outline" className="whitespace-nowrap">
                      Dashboard
                    </Button>
                  </Link>
                </div>
              )}
              {/* Auth UI */}
              {!authLoading && (
                isAuthenticated ? (
                  <UserMenu />
                ) : (
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => setShowAuthModal(true)}
                    className="gap-1.5"
                  >
                    <span className="hidden sm:inline">Sign In</span>
                    <span className="sm:hidden">Login</span>
                  </Button>
                )
              )}
            </div>
          </div>
        </Container>
      </header>

      {/* Hero Section */}
      <section className="relative min-h-[500px] lg:min-h-[600px] flex items-center overflow-hidden pt-16">
        {/* Background Video or Image */}
        <div className="absolute inset-0">
          {cohort.heroVideoUrl ? (
            <video
              autoPlay
              loop
              muted
              playsInline
              poster={cohort.image}
              className="w-full h-full object-cover"
            >
              <source src={cohort.heroVideoUrl} type="video/mp4" />
            </video>
          ) : (
            <img
              src={cohort.image}
              alt={cohort.name}
              className="w-full h-full object-cover"
            />
          )}
          {/* Gradient overlays */}
          <div className={`absolute inset-0 bg-gradient-to-r ${cohort.color} opacity-90`} />
          <div className="absolute inset-0 bg-gradient-to-t from-black/60 via-transparent to-black/30" />
        </div>

        <Container className="relative z-10">
          <ScrollReveal>
            <div className="max-w-3xl text-white">
              {/* Metadata badges */}
              <div className="flex flex-wrap gap-3 mb-6">
                {isEnrolled && (
                  <div className="flex items-center gap-2 bg-green-500 backdrop-blur-sm px-4 py-2 rounded-full text-sm font-medium">
                    <CheckCircle className="w-4 h-4" />
                    Enrolled
                  </div>
                )}
                <div className="flex items-center gap-2 bg-white/20 backdrop-blur-sm px-4 py-2 rounded-full text-sm font-medium">
                  <Clock className="w-4 h-4" />
                  {cohort.duration}
                </div>
                {/* <div className={`flex items-center gap-2 px-4 py-2 rounded-full text-sm font-medium backdrop-blur-sm ${cohort.level === "Beginner"
                    ? "bg-green-500/80"
                    : cohort.level === "Intermediate"
                      ? "bg-yellow-500/80 text-black"
                      : "bg-purple-500/80"
                  }`}>
                  <Star className="w-4 h-4" />
                  {cohort.level}
                </div> */}
                <div className="flex items-center gap-2 bg-white/20 backdrop-blur-sm px-4 py-2 rounded-full text-sm font-medium">
                  <Users className="w-4 h-4" />
                  {cohort.enrolledCount.toLocaleString()}+ enrolled
                </div>
                <div className="flex items-center gap-2 bg-white/20 backdrop-blur-sm px-4 py-2 rounded-full text-sm font-medium">
                  <Calendar className="w-4 h-4" />
                  Starts {cohort.startDate}
                </div>
              </div>

              {/* Title */}
              <h1 className="text-4xl md:text-5xl lg:text-6xl font-bold mb-4 drop-shadow-lg">
                {cohort.name}
              </h1>

              {/* Description */}
              <p className="text-xl text-white/90 mb-8 max-w-2xl leading-relaxed">
                {cohort.longDescription}
              </p>

              {/* CTA and Price */}
              <div className="flex flex-col sm:flex-row sm:flex-wrap sm:items-center gap-4 sm:gap-6">
                {isEnrolled ? (
                  <>
                    <Link to="/dashboard">
                      <Button
                        size="lg"
                        className="bg-white text-gray-900 hover:bg-white/90 shadow-xl shadow-black/20 w-full sm:w-auto"
                      >
                        Go to Dashboard
                      </Button>
                    </Link>
                    <div className="text-white">
                      <p className="text-sm text-white/80">
                        Enrolled on {new Date(enrollment!.enrolledAt).toLocaleDateString('en-US', {
                          month: 'short',
                          day: 'numeric',
                          year: 'numeric'
                        })}
                      </p>
                    </div>
                  </>
                ) : (
                  <>
                    <Button
                      onClick={handleEnrollClick}
                      size="lg"
                      className="bg-white text-gray-900 hover:bg-white/90 shadow-xl shadow-black/20 w-full sm:w-auto"
                    >
                      Enroll Now
                    </Button>
                    <div className="text-white">
                      <div className="flex items-center gap-2 sm:gap-3 flex-wrap">
                        <span className="text-2xl sm:text-3xl font-bold">₹{cohort.price.toLocaleString()}</span>
                        <div className="flex flex-col">
                          <span className="text-xs text-white/50">Regular price</span>
                          <span className="text-base sm:text-lg text-white/70 line-through">₹{cohort.originalPrice.toLocaleString()}</span>
                        </div>
                        <span className="flex items-center gap-1 bg-green-500 text-white px-2 py-1 rounded-full text-xs font-bold">
                          <TrendingUp className="w-3 h-3" />
                          {Math.round((1 - cohort.price / cohort.originalPrice) * 100)}% off
                        </span>
                      </div>
                      <p className="text-sm text-white/70 mt-1">Early bird pricing • Ends {cohort.startDate}</p>
                    </div>
                  </>
                )}
              </div>
            </div>
          </ScrollReveal>
        </Container>

        {/* Scroll indicator - bounces 3 times then stops */}
        <div
          className="absolute bottom-8 left-1/2 -translate-x-1/2"
          style={{ animation: 'bounce 1s ease-in-out 3' }}
        >
          <div className="w-6 h-10 border-2 border-white/50 rounded-full flex justify-center pt-2">
            <div className="w-1.5 h-3 bg-white/70 rounded-full" />
          </div>
        </div>
      </section>

      {/* Social Proof Bar */}
      {landingContent.stats && (
        <SocialProofBar stats={landingContent.stats} />
      )}

      {/* Company Logo Marquee */}
      {landingContent.companies.length > 0 && (
        <LogoMarquee
          logos={landingContent.companies.map(c => ({ name: c.name, logo: c.logo }))}
          title="Our Alumni Work At"
        />
      )}

      {/* Stats Section */}
      <StatsSection stats={landingContent.stats ?? undefined} />

      {/* Problem/Pain Points Section */}
      {painPoints.length > 0 && (
        <ProblemSection
          painPoints={painPoints}
          title="Sounds Familiar?"
          subtitle={`These are the challenges that hold back most ${cohort.name.toLowerCase().includes('ai') ? 'AI engineers' : 'engineers'}. Our cohort is designed to solve each one.`}
        />
      )}

      {/* Transformation Section */}
      {transformations.length > 0 && (
        <TransformationSection
          transformations={transformations}
          title="The Transformation"
          duration={cohort.duration}
        />
      )}

      {/* Why Different Section (optional - per-cohort) */}
      {cohort.whyDifferentCards && cohort.whyDifferentCards.length > 0 && (
        <WhyDifferentSection
          config={cohort.whyDifferent}
          cards={cohort.whyDifferentCards}
        />
      )}

      {/* Mentors Section */}
      {mentors.length > 0 && (
        <InstructorSection
          instructors={mentors}
          title={`Meet Your ${cohort.name} Mentors`}
          subtitle="Learn directly from engineers who've built systems at the world's top companies"
        />
      )}

      {/* Curriculum Section */}
      <Section variant="muted" padding="lg">
        <Container>
          <ScrollReveal>
            <div className="text-center mb-12">
              <Badge variant="default" size="md" className="mb-4">Curriculum</Badge>
              <h2 className="text-3xl md:text-4xl font-bold mb-4 text-foreground">What You'll Learn</h2>
              <p className="text-muted max-w-2xl mx-auto">
                A structured learning path designed to take you from fundamentals to advanced concepts.
              </p>
            </div>
          </ScrollReveal>

          {/* Linear timeline curriculum */}
          <div className="max-w-3xl mx-auto">
            <StaggerContainer className="relative">
              {/* Vertical timeline line */}
              <div className="absolute left-5 md:left-6 top-0 bottom-0 w-0.5 bg-gradient-to-b from-primary/50 via-primary/20 to-transparent" />

              {cohort.curriculum.map((module, index) => (
                <StaggerItem key={index}>
                  <div className="relative flex gap-4 md:gap-6 mb-8 last:mb-0 pl-2">
                    {/* Module number on timeline */}
                    <div className="relative z-10 flex-shrink-0">
                      <div className={`w-8 h-8 md:w-10 md:h-10 bg-gradient-to-br ${cohort.color} rounded-full flex items-center justify-center text-white font-bold text-sm md:text-base shadow-lg ring-4 ring-background`}>
                        {index + 1}
                      </div>
                    </div>

                    {/* Content card */}
                    <div className="flex-1 pb-2">
                      <div className="bg-card border border-border rounded-2xl p-5 md:p-6 hover:shadow-lg hover:border-primary/20 transition-all duration-300">
                        <h3 className="text-lg md:text-xl font-bold text-foreground mb-4">{module.title}</h3>
                        <ul className="space-y-3">
                          {module.topics.map((topic, topicIndex) => (
                            <li key={topicIndex} className="flex items-center gap-3 text-muted">
                              <div className="w-6 h-6 bg-primary/10 rounded-lg flex items-center justify-center flex-shrink-0">
                                <Play className="w-3 h-3 text-primary" />
                              </div>
                              <span className="text-sm md:text-base">{topic}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  </div>
                </StaggerItem>
              ))}
            </StaggerContainer>
          </div>
        </Container>
      </Section>

      {/* Everything You Need Section */}
      {cohort.features.length > 0 && (
        <EverythingYouNeedSection
          features={cohort.features}
          programOverview={cohort.programOverview}
          cohortName={cohort.name.includes("Engineer") ? cohort.name.replace(" Cohort", "") : `a ${cohort.name.replace(" Cohort", "")}`}
        />
      )}

      {/* Testimonials Section */}
      {testimonials.length > 0 && (
        <TestimonialWall
          testimonials={testimonials}
          title={`${cohort.name} Success Stories`}
          subtitle="See how our alumni transformed their careers after completing this cohort"
          showFilters={false}
        />
      )}

      {/* Achievement Section (optional - only shown if cohort has achievements) */}
      {achievements.length > 0 && (
        <AchievementSection achievements={achievements} />
      )}

      {/* Mentor Insights Section (optional - only shown if cohort has insights) */}
      {cohort.mentorInsights && cohort.mentorInsights.length > 0 && (
        <MentorInsightsSection
          insights={cohort.mentorInsights}
          config={cohort.mentorInsightsConfig}
        />
      )}

      {/* Pricing Section */}
      <Section id="pricing" variant="default" padding="lg">
        <Container>
          {isEnrolled ? (
            /* Enrolled State */
            <ScrollReveal>
              <div className="max-w-2xl mx-auto">
                <div className="bg-gradient-to-br from-green-500/10 to-emerald-500/5 border border-green-500/20 rounded-2xl p-8 text-center">
                  <div className="w-16 h-16 bg-green-500/20 rounded-full flex items-center justify-center mx-auto mb-6 ring-1 ring-green-500/30">
                    <CheckCircle className="w-8 h-8 text-green-500" />
                  </div>
                  <h2 className="text-2xl font-bold mb-2 text-foreground">You're Enrolled!</h2>
                  <p className="text-muted mb-6">
                    You have full access to this cohort. Start learning and build your skills.
                  </p>
                  <div className="flex flex-col sm:flex-row gap-4 justify-center items-center mb-6">
                    <Link to="/dashboard">
                      <Button size="lg" className="gap-2">
                        Go to Dashboard
                        <ArrowLeft className="w-4 h-4 rotate-180" />
                      </Button>
                    </Link>
                  </div>
                  <div className="pt-6 border-t border-green-500/20">
                    <p className="text-sm text-muted">
                      Enrolled on {new Date(enrollment!.enrolledAt).toLocaleDateString('en-US', {
                        weekday: 'long',
                        month: 'long',
                        day: 'numeric',
                        year: 'numeric'
                      })}
                    </p>
                  </div>
                </div>
              </div>
            </ScrollReveal>
          ) : (
            /* Not Enrolled - Show Pricing */
            <>
              <ScrollReveal>
                <div className="text-center mb-12">
                  <Badge variant="warning" size="md" className="mb-4">Pricing</Badge>
                  <h2 className="text-3xl md:text-4xl font-bold mb-4 text-foreground">Invest in Your Future</h2>
                  <p className="text-muted max-w-2xl mx-auto">
                    Choose a payment option that works best for you. All plans include full access to the cohort program.
                  </p>
                </div>
              </ScrollReveal>
              <StaggerContainer className="grid sm:grid-cols-2 lg:grid-cols-3 gap-6 max-w-5xl mx-auto pt-4">
                {pricingPlans.map((plan) => (
                  <StaggerItem key={plan.id}>
                    <PricingCard
                      plan={plan}
                      isSelected={selectedPlan === plan.id}
                      onSelect={() => setSelectedPlan(plan.id)}
                      onEnroll={() => {
                        setSelectedPlan(plan.id);
                        setShowPaymentModal(true);
                      }}
                    />
                  </StaggerItem>
                ))}
              </StaggerContainer>

              {/* Trust badges */}
              <div className="flex flex-col sm:flex-row flex-wrap justify-center gap-4 sm:gap-8 mt-12 pt-12 border-t border-border items-center">
                <div className="flex items-center gap-2 text-muted">
                  <Check className="w-5 h-5 text-success" />
                  <span>7-day money-back guarantee</span>
                </div>
                <div className="flex items-center gap-2 text-muted">
                  <Check className="w-5 h-5 text-success" />
                  <span>Secure payment via Razorpay</span>
                </div>
                <div className="flex items-center gap-2 text-muted">
                  <Check className="w-5 h-5 text-success" />
                  <span>Instant access after payment</span>
                </div>
              </div>
            </>
          )}
        </Container>
      </Section>

      {/* FAQ Section */}
      {faqs.length > 0 && (
        <FAQSection faqs={faqs} />
      )}

      {/* CTA Section */}
      <section className="py-20 lg:py-28 bg-[#020617]">
        <Container size="md">
          <ScrollReveal>
            <div className="text-center text-white">
              {isEnrolled ? (
                <>
                  <h2 className="text-3xl md:text-5xl font-bold mb-4">Continue Your Learning Journey</h2>
                  <p className="text-xl text-gray-300 mb-8 max-w-2xl mx-auto">
                    You're part of the {cohort.name}. Access your course materials and start building.
                  </p>
                  <Link to="/dashboard">
                    <Button
                      size="lg"
                      className="bg-primary hover:bg-primary/90 text-white shadow-[0_0_30px_rgba(168,85,247,0.5)] hover:shadow-[0_0_40px_rgba(168,85,247,0.7)]"
                    >
                      Access Your Course
                    </Button>
                  </Link>
                </>
              ) : (
                <>
                  <h2 className="text-3xl md:text-5xl font-bold mb-4">Ready to Transform Your Career?</h2>
                  <p className="text-xl text-gray-300 mb-8 max-w-2xl mx-auto">
                    Join {cohort.enrolledCount.toLocaleString()}+ engineers who have already enrolled in the {cohort.name}.
                  </p>
                  <a href="#pricing">
                    <Button
                      size="lg"
                      className="bg-primary hover:bg-primary/90 text-white shadow-[0_0_30px_rgba(168,85,247,0.5)] hover:shadow-[0_0_40px_rgba(168,85,247,0.7)]"
                    >
                      View Pricing
                    </Button>
                  </a>
                  <p className="text-gray-500 text-sm mt-4">
                    Starts {cohort.startDate} • Limited seats
                  </p>
                </>
              )}
            </div>
          </ScrollReveal>
        </Container>
      </section>

      {/* Footer */}
      <Footer contact={landingContent.contact} />

      {/* Auth Modal */}
      <AuthModal
        isOpen={showAuthModal}
        onClose={() => {
          setShowAuthModal(false);
          setPendingEnroll(false);
        }}
      />

      {/* Payment Modal */}
      {showPaymentModal && (
        <PaymentModal
          cohort={cohort}
          selectedPlan={selectedPlanData}
          user={user}
          isAuthenticated={isAuthenticated}
          onAuthRequired={handleAuthRequired}
          onClose={() => setShowPaymentModal(false)}
        />
      )}

      <ScrollToTop />
    </div>
  );
}

function PricingCard({ plan, isSelected, onSelect, onEnroll }: { plan: PricingPlan; isSelected: boolean; onSelect: () => void; onEnroll: () => void }) {
  const isUpfront = plan.id === "upfront";
  const isMonthly = plan.id === "monthly";
  const isTrial = plan.id === "trial";

  return (
    <div
      onClick={onSelect}
      className={cn(
        "relative bg-card border-2 rounded-2xl transition-all duration-300 cursor-pointer",
        isSelected
          ? "border-primary shadow-lg shadow-primary/20 ring-2 ring-primary/20"
          : "border-border hover:border-primary/50 hover:shadow-lg"
      )}
    >
      {/* Recommended badge */}
      {isUpfront && (
        <div className="absolute -top-3 left-1/2 -translate-x-1/2 z-10">
          <div className="flex items-center gap-1.5 bg-primary text-primary-foreground px-4 py-1.5 rounded-full text-sm font-semibold shadow-lg">
            <Star className="w-3.5 h-3.5 fill-current" />
            Best Value
          </div>
        </div>
      )}

      <div className="p-6 pt-8">
        {/* Badge */}
        <div className="text-center mb-4">
          <Badge variant={isUpfront ? "primary" : isTrial ? "success" : "warning"} className="mb-4">
            {plan.badge}
          </Badge>
          <h3 className="text-xl font-bold text-foreground">{plan.name}</h3>
        </div>

        {/* Price */}
        <div className="text-center py-6 border-y border-border my-4">
          {plan.originalPrice ? (
            <div className="mb-1">
              <span className="text-xs text-muted">Regular </span>
              <span className="text-muted line-through text-lg">₹{plan.originalPrice.toLocaleString()}</span>
            </div>
          ) : (
            <p className="text-lg mb-1">&nbsp;</p>
          )}
          <div className="flex items-baseline justify-center gap-1">
            <span className="text-4xl font-bold text-foreground">₹{(plan.price || plan.pricePerMonth)?.toLocaleString()}</span>
            {isMonthly && <span className="text-muted">/month</span>}
          </div>
          <p className="text-sm text-muted mt-2">+ 18% GST</p>
        </div>

        {/* Total */}
        <div className={cn(
          "rounded-xl p-4 mb-4",
          isSelected ? "bg-primary/10" : "bg-surface-1"
        )}>
          <div className="flex justify-between items-center gap-2">
            <span className="text-muted text-sm">{plan.description}</span>
            <span className="text-xl font-bold text-foreground whitespace-nowrap">₹{plan.total.toLocaleString()}</span>
          </div>
        </div>

        {/* Enroll Button */}
        <Button
          onClick={(e) => {
            e.stopPropagation();
            onEnroll();
          }}
          className="w-full"
          variant={isSelected ? "primary" : "outline"}
        >
          {isTrial ? "Start Trial" : "Enroll Now"}
        </Button>

        {/* Guarantee/Refund info */}
        <div className="mt-4 pt-4 border-t border-border">
          {isTrial ? (
            <p className="text-xs text-muted text-center">
              Limited content access • Non-refundable
            </p>
          ) : (
            <div className="flex items-center justify-center gap-1.5 text-success">
              <Check className="w-4 h-4" />
              <span className="text-xs font-medium">7-day full refund guarantee</span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

type PaymentStatus = 'idle' | 'creating-order' | 'processing-payment' | 'verifying' | 'success' | 'failed' | 'cancelled';

interface PaymentModalProps {
  cohort: Cohort;
  selectedPlan: PricingPlan;
  user: { id: string; name: string; email: string; phone?: string; avatar?: string } | null;
  isAuthenticated: boolean;
  onAuthRequired: () => void;
  onClose: () => void;
}

function PaymentModal({ cohort, selectedPlan, user, isAuthenticated, onAuthRequired, onClose }: PaymentModalProps) {
  const [paymentStatus, setPaymentStatus] = useState<PaymentStatus>('idle');
  const [errorMessage, setErrorMessage] = useState("");

  const handleConfirmPayment = async () => {
    if (!isAuthenticated || !user) {
      onAuthRequired();
      return;
    }

    setPaymentStatus('creating-order');
    setErrorMessage("");

    try {
      const { orderId, amount, currency, applicationId } = await api.createOrder({
        name: user.name,
        email: user.email,
        phone: user.phone || "",
        cohortId: cohort.id,
        paymentPlan: selectedPlan.id,
        amount: selectedPlan.total,
      });

      setPaymentStatus('processing-payment');

      const options = {
        key: import.meta.env.VITE_RAZORPAY_KEY_ID,
        amount: amount,
        currency: currency,
        name: "AlgoUniversity",
        description: `${cohort.name} - ${selectedPlan.name}`,
        order_id: orderId,
        handler: async (response: any) => {
          setPaymentStatus('verifying');
          try {
            const result = await api.verifyPayment({
              razorpay_order_id: response.razorpay_order_id,
              razorpay_payment_id: response.razorpay_payment_id,
              razorpay_signature: response.razorpay_signature,
              applicationId,
            });

            if (result.success) {
              try {
                await api.createEnrollment({
                  cohortId: cohort.id,
                  cohortSlug: cohort.slug,
                  paymentId: response.razorpay_payment_id,
                  orderId: response.razorpay_order_id,
                  amount: selectedPlan.total,
                });
              } catch (e) {
                console.error("Failed to create enrollment:", e);
              }
              setPaymentStatus('success');
            } else {
              setPaymentStatus('failed');
              setErrorMessage('Payment verification failed');
            }
          } catch (error) {
            setPaymentStatus('failed');
            setErrorMessage('Payment verification failed');
          }
        },
        modal: {
          ondismiss: () => {
            setPaymentStatus('cancelled');
          },
          confirm_close: true,
          escape: true,
          animation: true,
          backdropclose: false,
        },
        prefill: {
          name: user.name,
          email: user.email,
          contact: user.phone || "",
        },
        readonly: {
          email: true,
          contact: !!user.phone,
        },
        theme: {
          color: "#a855f7", // Match primary purple
        },
      };

      const rzp = new (window as any).Razorpay(options);
      rzp.open();
    } catch (error) {
      setPaymentStatus('failed');
      setErrorMessage('Failed to create order. Please try again.');
    }
  };

  const handleRetry = () => {
    setPaymentStatus('idle');
    setErrorMessage("");
  };

  // Modal card styles for different states
  const modalCardBase = "max-w-md w-full bg-gradient-to-br from-gray-900 to-black rounded-2xl backdrop-blur-sm";
  const successGlow = "border border-green-500/30 shadow-[0_0_50px_rgba(34,197,94,0.2)]";
  const errorGlow = "border border-red-500/30 shadow-[0_0_50px_rgba(239,68,68,0.2)]";
  const warningGlow = "border border-orange-500/30 shadow-[0_0_50px_rgba(249,115,22,0.2)]";
  const primaryGlow = "border border-primary/30 shadow-[0_0_50px_rgba(168,85,247,0.2)]";

  // Status screens
  if (paymentStatus === 'success') {
    return (
      <div className="fixed inset-0 bg-black/80 backdrop-blur-sm flex items-center justify-center z-50 p-4">
        <div className={cn(modalCardBase, successGlow)}>
          <div className="py-8 px-6 text-center">
            <div className="w-20 h-20 bg-green-500/20 rounded-full flex items-center justify-center mx-auto mb-6 ring-1 ring-green-500/30">
              <CheckCircle className="w-12 h-12 text-green-500" />
            </div>
            <h2 className="text-2xl font-bold mb-4 text-white">Payment Successful!</h2>
            <p className="text-gray-400 mb-6">
              Welcome to {cohort.name}! Check your email for further instructions.
            </p>
            <Button onClick={onClose} className="w-full">
              Continue
            </Button>
          </div>
        </div>
      </div>
    );
  }

  if (paymentStatus === 'failed' || paymentStatus === 'cancelled') {
    const isCancelled = paymentStatus === 'cancelled';
    return (
      <div className="fixed inset-0 bg-black/80 backdrop-blur-sm flex items-center justify-center z-50 p-4">
        <div className={cn(modalCardBase, isCancelled ? warningGlow : errorGlow)}>
          <div className="py-8 px-6 text-center">
            <div className={cn(
              "w-20 h-20 rounded-full flex items-center justify-center mx-auto mb-6 ring-1",
              isCancelled ? "bg-orange-500/20 ring-orange-500/30" : "bg-red-500/20 ring-red-500/30"
            )}>
              <XCircle className={cn("w-12 h-12", isCancelled ? "text-orange-500" : "text-red-500")} />
            </div>
            <h2 className="text-2xl font-bold mb-4 text-white">
              {isCancelled ? 'Payment Cancelled' : 'Payment Failed'}
            </h2>
            <p className="text-gray-400 mb-6">
              {errorMessage || 'Your payment was not completed. Please try again.'}
            </p>
            <div className="flex gap-4">
              <Button onClick={onClose} variant="secondary" className="flex-1">
                Cancel
              </Button>
              <Button onClick={handleRetry} className="flex-1">
                Try Again
              </Button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (paymentStatus === 'creating-order' || paymentStatus === 'processing-payment' || paymentStatus === 'verifying') {
    return (
      <div className="fixed inset-0 bg-black/80 backdrop-blur-sm flex items-center justify-center z-50 p-4">
        <div className={cn(modalCardBase, primaryGlow)}>
          <div className="py-8 px-6 text-center">
            <div className="w-20 h-20 bg-primary/20 rounded-full flex items-center justify-center mx-auto mb-6 ring-1 ring-primary/30">
              <Loader2 className="w-12 h-12 text-primary animate-spin" />
            </div>
            <h2 className="text-2xl font-bold mb-4 text-white">
              {paymentStatus === 'creating-order' && 'Creating Order...'}
              {paymentStatus === 'processing-payment' && 'Processing Payment...'}
              {paymentStatus === 'verifying' && 'Verifying Payment...'}
            </h2>
            <p className="text-gray-400">
              Please do not close this window.
            </p>
          </div>
        </div>
      </div>
    );
  }

  // Confirmation screen
  return (
    <div className="fixed inset-0 bg-black/80 backdrop-blur-sm flex items-start sm:items-center justify-center z-50 p-4 overflow-y-auto">
      <div className={cn("max-w-lg w-full bg-gradient-to-br from-gray-900 to-black rounded-2xl my-auto", primaryGlow)}>
        <div className="flex items-center justify-between p-6 border-b border-white/10">
          <h2 className="text-xl font-bold text-white">Confirm Your Order</h2>
          <button onClick={onClose} className="text-gray-400 hover:text-white transition">
            <X className="w-6 h-6" />
          </button>
        </div>

        <div className="p-6">
          {/* Course Info */}
          <div className="flex items-start gap-4 mb-6 pb-6 border-b border-white/10">
            <img
              src={cohort.image}
              alt={cohort.name}
              className="w-20 h-14 object-cover rounded-lg ring-1 ring-white/10"
            />
            <div>
              <h3 className="font-semibold text-white">{cohort.name}</h3>
              <p className="text-sm text-gray-400">{cohort.duration}</p>
              {/* <p className="text-sm text-gray-400">{cohort.duration} • {cohort.level}</p> */}
            </div>
          </div>

          {/* User Info */}
          <div className="mb-6 pb-6 border-b border-white/10">
            <h4 className="text-sm font-medium text-gray-400 mb-3">Billing Details</h4>
            {isAuthenticated && user ? (
              <div className="space-y-2">
                <div className="flex justify-between gap-3 text-sm">
                  <span className="text-gray-400 flex-shrink-0">Name</span>
                  <span className="text-white text-right truncate">{user.name}</span>
                </div>
                <div className="flex justify-between gap-3 text-sm">
                  <span className="text-gray-400 flex-shrink-0">Email</span>
                  <span className="text-white text-right break-all">{user.email}</span>
                </div>
                {user.phone && (
                  <div className="flex justify-between gap-3 text-sm">
                    <span className="text-gray-400 flex-shrink-0">Phone</span>
                    <span className="text-white text-right">{user.phone}</span>
                  </div>
                )}
              </div>
            ) : (
              <div className="bg-white/5 rounded-xl p-4 text-center border border-white/10">
                <p className="text-sm text-gray-300 mb-2">Sign in to complete your purchase</p>
                <p className="text-xs text-gray-500">You'll be prompted to sign in when you proceed</p>
              </div>
            )}
          </div>

          {/* Order Summary */}
          <div className="mb-6">
            <h4 className="text-sm font-medium text-gray-400 mb-3">Order Summary</h4>
            <div className="bg-white/5 rounded-xl p-4 space-y-3 border border-white/10">
              <div className="flex justify-between">
                <span className="text-gray-400">{selectedPlan.name}</span>
                <span className="text-white">₹{(selectedPlan.price || selectedPlan.pricePerMonth)?.toLocaleString()}</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-gray-400">GST (18%)</span>
                <span className="text-white">₹{Math.round((selectedPlan.price || selectedPlan.pricePerMonth || 0) * 0.18).toLocaleString()}</span>
              </div>
              <div className="flex justify-between pt-3 border-t border-white/10">
                <span className="font-semibold text-white">Total</span>
                <span className="text-xl font-bold text-primary">₹{selectedPlan.total.toLocaleString()}</span>
              </div>
            </div>
          </div>

          {/* CTA */}
          <Button onClick={handleConfirmPayment} className="w-full" size="lg" glow>
            {isAuthenticated ? `Confirm & Pay ₹${selectedPlan.total.toLocaleString()}` : `Sign In & Pay ₹${selectedPlan.total.toLocaleString()}`}
          </Button>

          <p className="text-xs text-gray-500 text-center mt-4">
            By proceeding, you agree to our Terms of Service and Privacy Policy.
          </p>
        </div>
      </div>
    </div>
  );
}
