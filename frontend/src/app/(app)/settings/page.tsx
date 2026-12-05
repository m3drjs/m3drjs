"use client";
import * as React from "react";
import { Moon, Sun, Save, Cpu, ShieldCheck, LogOut, RefreshCw } from "lucide-react";
import { api } from "@/lib/api";
import type { AiStatus, User } from "@/lib/types";
import { useAuth, useTheme } from "@/components/providers";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { PageHeader } from "@/components/ui/misc";
import { useToast } from "@/components/ui/toast";
import { cn, formatDate } from "@/lib/utils";

interface Health {
  status: string;
  version: string;
  environment: string;
  ai_provider: string;
}

export default function SettingsPage() {
  const { user, setUser, logout } = useAuth();
  const { theme, setTheme } = useTheme();
  const toast = useToast();
  const [name, setName] = React.useState(user?.full_name ?? "");
  const [memory, setMemory] = React.useState(user?.preferences?.enable_memory !== false);
  const [saving, setSaving] = React.useState(false);
  const [health, setHealth] = React.useState<Health | null>(null);
  const [ai, setAi] = React.useState<AiStatus | null>(null);
  const [reindexing, setReindexing] = React.useState(false);

  const loadAi = React.useCallback(() => {
    api.get<AiStatus>("/system/ai").then(setAi).catch(() => setAi(null));
  }, []);

  React.useEffect(() => {
    fetch("/health")
      .then((r) => r.json())
      .then(setHealth)
      .catch(() => setHealth(null));
    loadAi();
  }, [loadAi]);

  async function reindex() {
    setReindexing(true);
    try {
      const r = await api.post<{ chunks: number; notes: number; embedding: string }>("/system/reindex");
      toast(`Re-indexed ${r.chunks} document chunks and ${r.notes} notes with ${r.embedding}`);
      loadAi();
    } catch (err) {
      toast(err instanceof Error ? err.message : "Re-index failed", "error");
    } finally {
      setReindexing(false);
    }
  }

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    try {
      const u = await api.patch<User>("/auth/me", { full_name: name, preferences: { enable_memory: memory } });
      setUser(u);
      toast("Settings saved");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Save failed", "error");
    } finally {
      setSaving(false);
    }
  }

  if (!user) return null;

  return (
    <div className="mx-auto max-w-3xl p-6 lg:p-8">
      <PageHeader title="Settings" description="Manage your profile, appearance and AI preferences." />
      <div className="space-y-4">
        <Card>
          <form onSubmit={save}>
            <CardHeader>
              <CardTitle>Profile</CardTitle>
              <CardDescription>Member since {formatDate(user.created_at)}</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="s-name">Full name</Label>
                  <Input id="s-name" value={name} onChange={(e) => setName(e.target.value)} />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="s-email">Email</Label>
                  <Input id="s-email" value={user.email} disabled />
                </div>
              </div>
              <label className="flex items-start gap-3 rounded-lg border p-3">
                <input type="checkbox" checked={memory} onChange={(e) => setMemory(e.target.checked)} className="mt-1 accent-violet-500" />
                <span>
                  <span className="block text-sm font-medium">Conversation memory by default</span>
                  <span className="text-xs text-muted-foreground">
                    The assistant uses earlier messages in a conversation as context. You can still toggle it per chat.
                  </span>
                </span>
              </label>
              <div className="flex justify-end">
                <Button type="submit" variant="gradient" loading={saving}>
                  <Save /> Save changes
                </Button>
              </div>
            </CardContent>
          </form>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Appearance</CardTitle>
            <CardDescription>NEXUS is designed dark-first, but light mode is fully supported.</CardDescription>
          </CardHeader>
          <CardContent className="grid grid-cols-2 gap-3">
            {(["dark", "light"] as const).map((t) => (
              <button
                key={t}
                onClick={() => setTheme(t)}
                className={cn(
                  "flex items-center gap-3 rounded-xl border p-4 text-left transition-colors",
                  theme === t ? "border-primary bg-primary/10" : "hover:bg-muted",
                )}
              >
                {t === "dark" ? <Moon className="size-5 text-violet-400" /> : <Sun className="size-5 text-amber-400" />}
                <span className="font-medium capitalize">{t}</span>
              </button>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Cpu className="size-4" /> AI & system
            </CardTitle>
            <CardDescription>Provider configuration is managed by the server administrator via environment variables.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-sm">
            <div className="flex items-center justify-between gap-3">
              <span className="text-muted-foreground">Language model</span>
              <span className="flex items-center gap-2 text-right">
                <Badge variant={!ai ? "secondary" : !ai.llm.ok ? "destructive" : ai.llm.generative ? "success" : "warning"}>
                  {ai?.llm.provider ?? health?.ai_provider ?? "unknown"}
                </Badge>
                <code className="text-xs text-muted-foreground">{ai?.llm.model ?? "—"}</code>
              </span>
            </div>
            <div className="flex items-center justify-between gap-3">
              <span className="text-muted-foreground">Embeddings</span>
              <span className="flex items-center gap-2 text-right">
                <Badge variant={!ai ? "secondary" : ai.embeddings.ok ? "default" : "destructive"}>{ai?.embeddings.provider ?? "unknown"}</Badge>
                <code className="text-xs text-muted-foreground">
                  {ai?.embeddings.model ?? "—"} · {ai?.embeddings.dim ?? "?"}d
                </code>
              </span>
            </div>
            {ai?.embeddings.index && (
              <div className="flex items-center justify-between gap-3">
                <span className="text-muted-foreground">Search index</span>
                <span className="flex items-center gap-2">
                  {ai.embeddings.index.stale > 0 ? (
                    <Badge variant="warning">{ai.embeddings.index.stale} of {ai.embeddings.index.vectors} vectors outdated</Badge>
                  ) : (
                    <Badge variant="success">{ai.embeddings.index.vectors} vectors up to date</Badge>
                  )}
                  <Button size="sm" variant="outline" onClick={reindex} loading={reindexing} title="Re-embed all your documents and notes">
                    <RefreshCw /> Re-index
                  </Button>
                </span>
              </div>
            )}
            <div className="flex justify-between">
              <span className="text-muted-foreground">API status</span>
              <Badge variant={health?.status === "ok" ? "success" : "destructive"}>{health?.status ?? "unreachable"}</Badge>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">Version</span>
              <span>{health?.version ?? "—"}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">Environment</span>
              <span>{health?.environment ?? "—"}</span>
            </div>
            {ai && !ai.llm.ok && (
              <p className="rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-xs text-red-500">{ai.llm.error}</p>
            )}
            {ai && !ai.embeddings.ok && (
              <p className="rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-xs text-red-500">{ai.embeddings.error}</p>
            )}
            {ai?.llm.ok && !ai.llm.generative && (
              <p className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-500">
                Running with the offline mock model: answers are extractive and quizzes, flashcards, study plans and summaries use
                built-in rules. Set <code>AI_PROVIDER</code> to <code>openai</code>, <code>anthropic</code>, <code>gemini</code> or{" "}
                <code>ollama</code> (plus its API key) on the backend to have a real model write them.
              </p>
            )}
            {(ai?.embeddings.index?.stale ?? 0) > 0 && (
              <p className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-500">
                Some documents or notes were embedded with a different model and are skipped by semantic search. Click Re-index to fix.
              </p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <ShieldCheck className="size-4" /> Security
            </CardTitle>
            <CardDescription>Your data is isolated to your account. Sessions use signed JWT tokens.</CardDescription>
          </CardHeader>
          <CardContent>
            <Button variant="outline" onClick={logout}>
              <LogOut /> Sign out of this device
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
