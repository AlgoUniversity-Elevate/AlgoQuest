// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { Link, isRouteErrorResponse, useLoaderData, useRouteError } from "react-router";
import { Award, ExternalLink, Flame, Github, Layers, Lock, Trophy } from "lucide-react";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";
const OG_IMAGE = "/YOUR-FILE.png";

interface PublicProject {
  id: number;
  title: string;
  description: string;
  tech_stack: string[];
  github_url: string;
  demo_video_link: string;
}

interface PublicProfileData {
  handle: string;
  name: string;
  headline: string;
  badges?: { name: string; unlocked_at: string }[];
  streak?: { current: number; longest: number; total_active_days: number };
  projects?: PublicProject[];
  certificates?: { title?: string; name?: string }[];
}

export async function loader({ params, request }: { params: { handle?: string }; request: Request }) {
  const handle = (params.handle ?? "").toLowerCase();
  const res = await fetch(`${API_BASE_URL}/api/public/u/${encodeURIComponent(handle)}/`);
  if (res.status === 404) throw new Response("Profile not found", { status: 404 });
  if (!res.ok) throw new Response("Could not load profile", { status: 502 });
  const profile = (await res.json()) as PublicProfileData;
  return { profile, origin: new URL(request.url).origin };
}

export function meta({ data }: { data?: { profile: PublicProfileData; origin: string } }) {
  if (!data) return [{ title: "Profile not found | AlgoQuest" }];
  const { profile, origin } = data;
  const title = `${profile.name} | AlgoQuest portfolio`;
  const description = profile.headline || `${profile.name}'s learning portfolio on AlgoQuest.`;
  return [
    { title },
    { name: "description", content: description },
    { property: "og:title", content: title },
    { property: "og:description", content: description },
    { property: "og:type", content: "profile" },
    { property: "og:url", content: `${origin}/u/${profile.handle}` },
    { property: "og:image", content: `${origin}${OG_IMAGE}` },
    { name: "twitter:card", content: "summary_large_image" },
    { name: "twitter:title", content: title },
    { name: "twitter:description", content: description },
  ];
}

function safeUrl(url?: string): string | null {
  try {
    const u = new URL(url ?? "");
    return u.protocol === "https:" || u.protocol === "http:" ? u.toString() : null;
  } catch {
    return null;
  }
}

function Section({ icon, title, children }: { icon: React.ReactNode; title: string; children: React.ReactNode }) {
  return (
    <section className="rounded-xl border border-white/10 bg-gray-900 p-5">
      <h2 className="mb-4 flex items-center gap-2 text-lg font-semibold">
        {icon}
        {title}
      </h2>
      {children}
    </section>
  );
}

export default function PublicProfilePage() {
  const { profile: p } = useLoaderData<typeof loader>();
  const initial = (p.name || p.handle).charAt(0).toUpperCase();
  const sharesAnything =
    p.badges !== undefined || p.streak !== undefined || p.projects !== undefined || p.certificates !== undefined;

  return (
    <main className="mx-auto min-h-screen max-w-3xl space-y-6 bg-gray-950 px-4 py-10 text-white">
      <header className="flex items-center gap-4">
        <div className="flex h-16 w-16 shrink-0 items-center justify-center rounded-full bg-emerald-600 text-2xl font-bold">
          {initial}
        </div>
        <div>
          <h1 className="text-2xl font-bold">{p.name}</h1>
          <p className="text-sm text-gray-400">@{p.handle}</p>
          {p.headline && <p className="mt-1 text-gray-300">{p.headline}</p>}
        </div>
      </header>

      {!sharesAnything && (
        <p className="text-gray-400">This learner hasn&apos;t shared any sections yet.</p>
      )}

      {p.streak !== undefined && (
        <Section icon={<Flame className="h-5 w-5 text-orange-400" />} title="Learning streak">
          <div className="grid grid-cols-3 gap-3 text-center">
            <div className="rounded-lg bg-gray-800 p-3">
              <p className="text-2xl font-bold">{p.streak.current}</p>
              <p className="text-xs text-gray-400">Current</p>
            </div>
            <div className="rounded-lg bg-gray-800 p-3">
              <p className="text-2xl font-bold">{p.streak.longest}</p>
              <p className="text-xs text-gray-400">Longest</p>
            </div>
            <div className="rounded-lg bg-gray-800 p-3">
              <p className="text-2xl font-bold">{p.streak.total_active_days}</p>
              <p className="text-xs text-gray-400">Active days</p>
            </div>
          </div>
        </Section>
      )}

      {p.badges !== undefined && (
        <Section icon={<Trophy className="h-5 w-5 text-yellow-400" />} title="Badges">
          {p.badges.length === 0 ? (
            <p className="text-sm text-gray-400">No badges unlocked yet.</p>
          ) : (
            <ul className="flex flex-wrap gap-2">
              {p.badges.map((b) => (
                <li key={b.name} className="rounded-full border border-white/10 bg-gray-800 px-3 py-1 text-sm">
                  {b.name}
                </li>
              ))}
            </ul>
          )}
        </Section>
      )}

      {p.projects !== undefined && (
        <Section icon={<Layers className="h-5 w-5 text-emerald-400" />} title="Projects">
          {p.projects.length === 0 ? (
            <p className="text-sm text-gray-400">No approved projects yet.</p>
          ) : (
            <ul className="space-y-4">
              {p.projects.map((proj) => {
                const repo = safeUrl(proj.github_url);
                const demo = safeUrl(proj.demo_video_link);
                return (
                  <li key={proj.id} className="rounded-lg bg-gray-800 p-4">
                    <h3 className="font-medium">{proj.title}</h3>
                    {proj.description && <p className="mt-1 text-sm text-gray-300">{proj.description}</p>}
                    <div className="mt-2 flex flex-wrap gap-1">
                      {proj.tech_stack.map((t) => (
                        <span key={t} className="rounded-full bg-gray-700 px-2 py-0.5 text-xs text-gray-300">
                          {t}
                        </span>
                      ))}
                    </div>
                    <div className="mt-3 flex gap-4 text-sm">
                      {repo && (
                        <a href={repo} target="_blank" rel="noopener noreferrer" className="flex items-center gap-1 text-emerald-400 hover:underline">
                          <Github className="h-4 w-4" /> Code
                        </a>
                      )}
                      {demo && (
                        <a href={demo} target="_blank" rel="noopener noreferrer" className="flex items-center gap-1 text-emerald-400 hover:underline">
                          <ExternalLink className="h-4 w-4" /> Demo
                        </a>
                      )}
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
        </Section>
      )}

      {p.certificates !== undefined && (
        <Section icon={<Award className="h-5 w-5 text-sky-400" />} title="Certificates">
          {p.certificates.length === 0 ? (
            <p className="text-sm text-gray-400">No certificates yet.</p>
          ) : (
            <ul className="list-disc space-y-1 pl-5">
              {p.certificates.map((c, i) => (
                <li key={i}>{c.title ?? c.name}</li>
              ))}
            </ul>
          )}
        </Section>
      )}

      <footer className="pt-4 text-center text-sm text-gray-500">
        Learning on{" "}
        <Link to="/" className="text-emerald-400 hover:underline">
          AlgoQuest
        </Link>
      </footer>
    </main>
  );
}

export function ErrorBoundary() {
  const error = useRouteError();
  const notFound = isRouteErrorResponse(error) && error.status === 404;
  return (
    <main className="mx-auto flex min-h-screen max-w-md flex-col items-center justify-center gap-3 bg-gray-950 px-4 text-center text-white">
      <Lock className="h-8 w-8 text-gray-400" />
      <h1 className="text-xl font-semibold">
        {notFound ? "This profile is private or doesn't exist" : "Something went wrong"}
      </h1>
      <Link to="/" className="text-emerald-400 hover:underline">
        Back to AlgoQuest
      </Link>
    </main>
  );
}
