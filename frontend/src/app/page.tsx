"use client";
import { useEffect } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowRight,
  BookMarked,
  Brain,
  FileSearch,
  GraduationCap,
  KanbanSquare,
  LayoutDashboard,
  Lock,
  Code2,
} from "lucide-react";
import { useAuth } from "@/components/providers";
import { Logo } from "@/components/logo";
import { Button } from "@/components/ui/button";

const FEATURES = [
  { icon: Brain, title: "AI Assistant", text: "Streaming chat with conversation memory, markdown, and answers grounded in your own files." },
  { icon: FileSearch, title: "Document Intelligence", text: "Upload PDFs and text. Get summaries, key points, and Q&A with page-level citations." },
  { icon: BookMarked, title: "Knowledge Vault", text: "Notes with tags and categories, plus semantic search and automatic related-note links." },
  { icon: KanbanSquare, title: "Productivity Manager", text: "Projects, drag-and-drop Kanban, due dates, priorities and productivity reports." },
  { icon: GraduationCap, title: "Learning Studio", text: "Generate quizzes and flashcards from documents, study with spaced repetition, track progress." },
  { icon: LayoutDashboard, title: "Smart Dashboard", text: "A single overview of your work with personalized AI insights." },
];

export default function Home() {
  const { user, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading && user) router.replace("/dashboard");
  }, [user, loading, router]);

  if (loading || user) {
    return (
      <div className="grid min-h-screen place-items-center">
        <div className="size-8 animate-spin rounded-full border-2 border-primary border-t-transparent" />
      </div>
    );
  }

  return (
    <div className="relative min-h-screen overflow-hidden">
      <div className="pointer-events-none absolute -left-40 -top-40 size-[36rem] rounded-full bg-violet-600/20 blur-3xl" />
      <div className="pointer-events-none absolute -right-40 top-40 size-[32rem] rounded-full bg-sky-500/10 blur-3xl" />

      <header className="relative mx-auto flex max-w-6xl items-center justify-between px-6 py-5">
        <Logo />
        <div className="flex gap-2">
          <Button asChild variant="ghost">
            <Link href="/login">Sign in</Link>
          </Button>
          <Button asChild variant="gradient">
            <Link href="/register">Get started</Link>
          </Button>
        </div>
      </header>

      <section className="relative mx-auto max-w-4xl px-6 pb-16 pt-16 text-center sm:pt-24">
        <span className="inline-flex items-center gap-2 rounded-full border bg-card/60 px-3 py-1 text-xs text-muted-foreground">
          <span className="size-1.5 rounded-full bg-emerald-400" /> Open source · Self-hostable · Works offline with the mock model
        </span>
        <h1 className="mt-6 text-4xl font-semibold leading-tight tracking-tight sm:text-6xl">
          Your AI-powered
          <br />
          <span className="gradient-text">personal workspace</span>
        </h1>
        <p className="mx-auto mt-5 max-w-2xl text-lg text-muted-foreground">
          NEXUS AI brings chat, documents, notes, tasks and learning into one place, and every part of it can use AI.
        </p>
        <div className="mt-8 flex flex-wrap justify-center gap-3">
          <Button asChild size="lg" variant="gradient">
            <Link href="/register">
              Create free workspace <ArrowRight />
            </Link>
          </Button>
          <Button asChild size="lg" variant="outline">
            <Link href="/login">I already have an account</Link>
          </Button>
        </div>
      </section>

      <section className="relative mx-auto grid max-w-6xl gap-4 px-6 pb-20 sm:grid-cols-2 lg:grid-cols-3">
        {FEATURES.map(({ icon: Icon, title, text }) => (
          <div key={title} className="rounded-xl border bg-card/60 p-6 backdrop-blur transition-colors hover:border-primary/40">
            <div className="mb-4 grid size-10 place-items-center rounded-lg bg-gradient-to-br from-violet-600 to-sky-500 text-white">
              <Icon className="size-5" />
            </div>
            <h3 className="font-semibold">{title}</h3>
            <p className="mt-2 text-sm text-muted-foreground">{text}</p>
          </div>
        ))}
      </section>

      <footer className="relative border-t">
        <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-3 px-6 py-6 text-sm text-muted-foreground sm:flex-row">
          <span className="flex items-center gap-2">
            <Lock className="size-4" /> Hashed passwords, JWT auth, and per-user data isolation
          </span>
          <a href="https://github.com/m3drjs/m3drjs" target="_blank" rel="noopener noreferrer" className="flex items-center gap-2 hover:text-foreground">
            <Code2 className="size-4" /> Source on GitHub
          </a>
        </div>
      </footer>
    </div>
  );
}
