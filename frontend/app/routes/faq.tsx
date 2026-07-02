import { useState } from "react";
import { Link, useLoaderData } from "react-router";
import { motion, AnimatePresence } from "motion/react";
import { ChevronDown, Mail, MessageCircle } from "lucide-react";
import { Container, Badge, Button } from "~/components/ui";
import { ScrollReveal } from "~/components/animations";
import { Footer } from "~/components/layout";
import { api } from "~/lib/api";
import { cn } from "~/lib/utils";
import { useAuth } from "~/lib/auth";
import { UserMenu } from "~/components/auth";
import { useTheme } from "~/lib/theme";

export async function loader() {
  const content = await api.getLandingPageContent().catch(() => null);
  return { faqs: content?.faqs ?? [] };
}

export function meta() {
  return [
    { title: "FAQ | AlgoUniversity" },
    { name: "description", content: "Frequently asked questions about AlgoUniversity cohort programs." },
  ];
}

const categories = ["All", "Program", "Payments", "Support", "Career"] as const;
type Category = (typeof categories)[number];

interface FAQ {
  question: string;
  answer: string;
  category: Exclude<Category, "All">;
}

// Fallback FAQs shown if the API returns no data
const fallbackFaqs: FAQ[] = [
  // Program
  {
    category: "Program",
    question: "What is the time commitment required?",
    answer:
      "Our cohort programs require approximately 10–15 hours per week. This includes live sessions, self-paced learning, and project work. The schedule is designed so you can complete the program alongside a full-time job.",
  },
  {
    category: "Program",
    question: "Do I need prior experience to join?",
    answer:
      "It depends on the cohort. Our AI Development cohort is beginner-friendly and requires only basic programming knowledge. The AI Engineer and System Design cohorts are better suited for developers with 1–2+ years of experience. Check individual cohort pages for specific requirements.",
  },
  {
    category: "Program",
    question: "How are live sessions conducted?",
    answer:
      "Live sessions are conducted via Zoom and are typically 2–3 hours long. All sessions are recorded and available for replay inside your course hub, so you never miss a class even if you can't attend live.",
  },
  {
    category: "Program",
    question: "Will I get a certificate on completion?",
    answer:
      "Yes. You'll receive a verified certificate of completion that you can share directly on LinkedIn and with employers. The certificate is issued after you complete all modules and projects.",
  },
  {
    category: "Program",
    question: "How long do I have access to the course material?",
    answer:
      "You get lifetime access to all recorded sessions, notes, and resources from your cohort. New content and updates are included at no extra cost.",
  },

  // Payments
  {
    category: "Payments",
    question: "What payment options are available?",
    answer:
      "We offer three options: Pay Upfront (best value, one-time payment), Monthly EMI (split across instalments), and Starter Access (2-week trial with limited content). All prices are inclusive of 18% GST. Payments are processed securely via Razorpay.",
  },
  {
    category: "Payments",
    question: "Is there a refund policy?",
    answer:
      "Yes. We offer a 7-day no-questions-asked full refund policy on Upfront and EMI plans. If you're not satisfied within the first week, email us at contact@algoelevate.ai and we'll process your refund promptly. Starter Access (trial) is non-refundable.",
  },
  {
    category: "Payments",
    question: "Are there any scholarships or discounts available?",
    answer:
      "We occasionally run early bird offers and limited-time discounts — these are announced via our newsletter and on the cohort page. We also offer referral discounts if you refer a friend who enrols.",
  },
  {
    category: "Payments",
    question: "Is my payment information secure?",
    answer:
      "All payments are processed through Razorpay, which is PCI-DSS compliant. We do not store your card details on our servers.",
  },

  // Support
  {
    category: "Support",
    question: "What kind of support do I get during the program?",
    answer:
      "You get access to industry mentors, teaching assistants, and a peer community. This includes 1-on-1 mentorship sessions, live Q&A, code reviews, and a dedicated community channel for async discussions.",
  },
  {
    category: "Support",
    question: "I'm stuck on a concept — how do I get help?",
    answer:
      "Post your question in the community channel and a TA or fellow student will typically respond within a few hours. You can also book a 1-on-1 session with your assigned mentor for deeper help.",
  },
  {
    category: "Support",
    question: "Can I pause the program if something comes up?",
    answer:
      "Yes. You can defer to the next cohort batch if you need to pause due to personal or work circumstances. Reach out to us at contact@algoelevate.ai and we'll sort it out.",
  },

  // Career
  {
    category: "Career",
    question: "What career outcomes can I expect?",
    answer:
      "Our alumni have gone on to join companies like Google, Microsoft, Amazon, Flipkart, and many funded startups. We have an 85%+ placement rate with an average salary increase of 2–3x for active job seekers who complete the program.",
  },
  {
    category: "Career",
    question: "Do you provide placement assistance?",
    answer:
      "Yes. We offer resume reviews, mock interviews, LinkedIn profile optimisation, and direct referrals to our hiring partner network. Career support is included in all full cohort enrolments.",
  },
  {
    category: "Career",
    question: "Is this program recognised by employers?",
    answer:
      "AlgoUniversity is backed by Y Combinator and our certificates are recognised across the industry. Many of our hiring partners actively recruit from our alumni network.",
  },
];

function FAQItem({ faq, isOpen, onToggle }: { faq: FAQ; isOpen: boolean; onToggle: () => void }) {
  return (
    <div className="border-b border-border last:border-b-0">
      <button
        onClick={onToggle}
        className="w-full flex items-start justify-between py-5 text-left gap-4"
      >
        <span className="text-base sm:text-lg font-medium text-foreground leading-snug">
          {faq.question}
        </span>
        <motion.div
          animate={{ rotate: isOpen ? 180 : 0 }}
          transition={{ duration: 0.2 }}
          className="flex-shrink-0 mt-0.5"
        >
          <ChevronDown className="w-5 h-5 text-muted" />
        </motion.div>
      </button>
      <AnimatePresence initial={false}>
        {isOpen && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2, ease: "easeInOut" }}
            className="overflow-hidden"
          >
            <p className="pb-5 text-muted leading-relaxed">{faq.answer}</p>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

export default function FAQPage() {
  const { faqs: apiFaqs } = useLoaderData<typeof loader>();
  const [activeCategory, setActiveCategory] = useState<Category>("All");
  const [openIndex, setOpenIndex] = useState<number | null>(0);
  const { isAuthenticated, isLoading: authLoading } = useAuth();
  const { colorMode } = useTheme();
  const isDark = colorMode === "dark";
  const logoSrc = isDark ? "/AlgoU_yc_white.png" : "/AlgoU_yc_black.png";

  const faqList = (apiFaqs && apiFaqs.length > 0 ? apiFaqs : fallbackFaqs) as FAQ[];
  const filtered =
    activeCategory === "All" ? faqList : faqList.filter((f) => f.category === activeCategory);

  const handleCategoryChange = (cat: Category) => {
    setActiveCategory(cat);
    setOpenIndex(0);
  };

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header
        className={cn(
          "backdrop-blur-lg border-b sticky top-0 z-50",
          isDark
            ? "bg-zinc-900/90 border-zinc-800"
            : "bg-white/90 border-zinc-200"
        )}
      >
        <Container>
          <div className={cn("flex items-center justify-between h-16", isDark && "force-dark")}>
            <Link to="/">
              <img src={logoSrc} alt="AlgoUniversity" className="h-12" />
            </Link>
            {!authLoading && (
              isAuthenticated ? (
                <UserMenu />
              ) : (
                <Link to="/signin">
                  <Button variant="ghost" size="sm">Sign In</Button>
                </Link>
              )
            )}
          </div>
        </Container>
      </header>

      {/* Hero */}
      <section className="relative py-20 sm:py-28 overflow-hidden">
        {/* Background glow */}
        <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[600px] h-[300px] bg-primary/5 rounded-full blur-3xl pointer-events-none" />

        <Container size="md">
          <ScrollReveal>
            <div className="text-center">
              <Badge variant="primary" size="md" className="mb-5">Help Centre</Badge>
              <h1 className="text-4xl sm:text-5xl md:text-6xl font-bold text-foreground mb-5 leading-tight">
                Frequently Asked<br />
                <span className="text-primary">Questions</span>
              </h1>
              <p className="text-lg text-muted max-w-xl mx-auto">
                Everything you need to know about our cohort programs.
                Can't find your answer?{" "}
                <a
                  href="mailto:contact@algoelevate.ai"
                  className="text-primary hover:underline"
                >
                  Drop us a message.
                </a>
              </p>
            </div>
          </ScrollReveal>
        </Container>
      </section>

      {/* Category Tabs */}
      <div className="border-b border-border bg-surface-1/50 sticky top-16 z-40 backdrop-blur-sm">
        <Container>
          <div className="flex items-center gap-1 overflow-x-auto py-3 no-scrollbar">
            {categories.map((cat) => (
              <button
                key={cat}
                onClick={() => handleCategoryChange(cat)}
                className={cn(
                  "px-4 py-2 rounded-lg text-sm font-medium whitespace-nowrap transition-all duration-200 flex-shrink-0",
                  activeCategory === cat
                    ? "bg-primary text-primary-foreground"
                    : "text-muted hover:text-foreground hover:bg-surface-2"
                )}
              >
                {cat}
                <span className={cn(
                  "ml-2 text-xs px-1.5 py-0.5 rounded-full",
                  activeCategory === cat
                    ? "bg-white/20 text-white"
                    : "bg-surface-2 text-muted"
                )}>
                  {cat === "All" ? faqList.length : faqList.filter(f => f.category === cat).length}
                </span>
              </button>
            ))}
          </div>
        </Container>
      </div>

      {/* FAQ List */}
      <section className="py-16">
        <Container size="md">
          <AnimatePresence mode="wait">
            <motion.div
              key={activeCategory}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -10 }}
              transition={{ duration: 0.2 }}
            >
              <div className="bg-card rounded-2xl border border-border px-6 md:px-10 divide-y-0">
                {filtered.map((faq, index) => (
                  <FAQItem
                    key={`${activeCategory}-${index}`}
                    faq={faq}
                    isOpen={openIndex === index}
                    onToggle={() => setOpenIndex(openIndex === index ? null : index)}
                  />
                ))}
              </div>
            </motion.div>
          </AnimatePresence>
        </Container>
      </section>

      {/* Still have questions CTA */}
      <section className="py-16 border-t border-border">
        <Container size="md">
          <ScrollReveal>
            <div className="bg-gradient-to-br from-surface-1 to-surface-2 border border-border rounded-2xl p-8 sm:p-12 text-center">
              <h2 className="text-2xl sm:text-3xl font-bold text-foreground mb-3">
                Still have questions?
              </h2>
              <p className="text-muted mb-8 max-w-md mx-auto">
                Our team typically responds within a few hours on weekdays.
              </p>
              <div className="flex flex-col sm:flex-row gap-4 justify-center">
                <a href="mailto:contact@algoelevate.ai">
                  <Button variant="primary" size="lg" className="gap-2 w-full sm:w-auto">
                    <Mail className="w-4 h-4" />
                    Email Us
                  </Button>
                </a>
                <Link to="/">
                  <Button variant="outline" size="lg" className="gap-2 w-full sm:w-auto">
                    <MessageCircle className="w-4 h-4" />
                    View Cohorts
                  </Button>
                </Link>
              </div>
              <p className="text-xs text-muted mt-6">
                contact@algoelevate.ai &nbsp;·&nbsp; +91 8790191552
              </p>
            </div>
          </ScrollReveal>
        </Container>
      </section>

      <Footer />
    </div>
  );
}
