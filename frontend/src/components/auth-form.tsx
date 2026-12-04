"use client";
import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Brain, FileSearch, KanbanSquare, GraduationCap } from "lucide-react";
import { useAuth } from "@/components/providers";
import { Logo } from "@/components/logo";
import { Button } from "@/components/ui/button";
import { Input, Label } from "@/components/ui/input";

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const { login, register, user } = useAuth();
  const router = useRouter();
  const [email, setEmail] = React.useState("");
  const [password, setPassword] = React.useState("");
  const [name, setName] = React.useState("");
  const [error, setError] = React.useState<string | null>(null);
  const [busy, setBusy] = React.useState(false);

  React.useEffect(() => {
    if (user) router.replace("/dashboard");
  }, [user, router]);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      if (mode === "login") await login(email, password);
      else await register(email, password, name);
      router.replace("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  }

  const features = [
    { icon: Brain, text: "Streaming AI assistant with memory" },
    { icon: FileSearch, text: "Ask questions about your PDFs with citations" },
    { icon: KanbanSquare, text: "Kanban tasks & productivity reports" },
    { icon: GraduationCap, text: "Auto-generated quizzes & flashcards" },
  ];

  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <div className="relative hidden overflow-hidden bg-gradient-to-br from-[#0b0f1f] via-[#141a3a] to-[#1d1446] p-12 lg:flex lg:flex-col lg:justify-between">
        <div className="absolute -left-20 top-20 size-80 rounded-full bg-violet-600/30 blur-3xl" />
        <div className="absolute -bottom-10 right-0 size-96 rounded-full bg-sky-500/20 blur-3xl" />
        <div className="relative text-white">
          <Logo />
        </div>
        <div className="relative space-y-6 text-white">
          <h2 className="text-4xl font-semibold leading-tight">
            Your second brain,
            <br />
            <span className="gradient-text">powered by AI.</span>
          </h2>
          <ul className="space-y-3">
            {features.map(({ icon: Icon, text }) => (
              <li key={text} className="flex items-center gap-3 text-white/80">
                <span className="grid size-8 place-items-center rounded-lg bg-white/10">
                  <Icon className="size-4" />
                </span>
                {text}
              </li>
            ))}
          </ul>
        </div>
        <p className="relative text-xs text-white/50">© {new Date().getFullYear()} NEXUS AI · Open source</p>
      </div>

      <div className="flex items-center justify-center p-6">
        <form onSubmit={onSubmit} className="w-full max-w-sm space-y-5 animate-fade-in">
          <div className="lg:hidden">
            <Logo />
          </div>
          <div>
            <h1 className="text-2xl font-semibold">{mode === "login" ? "Welcome back" : "Create your workspace"}</h1>
            <p className="mt-1 text-sm text-muted-foreground">
              {mode === "login" ? "Sign in to continue to NEXUS AI." : "It takes less than a minute."}
            </p>
          </div>
          {mode === "register" && (
            <div className="space-y-2">
              <Label htmlFor="name">Full name</Label>
              <Input id="name" value={name} onChange={(e) => setName(e.target.value)} placeholder="Ada Lovelace" />
            </div>
          )}
          <div className="space-y-2">
            <Label htmlFor="email">Email</Label>
            <Input
              id="email"
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="password">Password</Label>
            <Input
              id="password"
              type="password"
              required
              minLength={mode === "register" ? 8 : undefined}
              autoComplete={mode === "login" ? "current-password" : "new-password"}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder={mode === "register" ? "At least 8 characters" : "••••••••"}
            />
          </div>
          {error && (
            <p role="alert" className="rounded-md border border-red-500/30 bg-red-500/10 px-3 py-2 text-sm text-red-400">
              {error}
            </p>
          )}
          <Button type="submit" variant="gradient" className="w-full" loading={busy}>
            {mode === "login" ? "Sign in" : "Create account"}
          </Button>
          <p className="text-center text-sm text-muted-foreground">
            {mode === "login" ? "New to NEXUS AI? " : "Already have an account? "}
            <Link href={mode === "login" ? "/register" : "/login"} className="text-primary hover:underline">
              {mode === "login" ? "Create an account" : "Sign in"}
            </Link>
          </p>
        </form>
      </div>
    </div>
  );
}
