"use client";
import Link from "next/link";
import {
  MessageSquare,
  FileText,
  BookMarked,
  CheckCircle2,
  GraduationCap,
  Lightbulb,
  ArrowRight,
  AlertTriangle,
  Plus,
} from "lucide-react";
import { useApi } from "@/lib/hooks";
import { useAuth } from "@/components/providers";
import type { Dashboard } from "@/lib/types";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Progress, Skeleton } from "@/components/ui/misc";

function greeting() {
  const h = new Date().getHours();
  return h < 12 ? "Good morning" : h < 18 ? "Good afternoon" : "Good evening";
}

const PRIORITY_VARIANT = { high: "destructive", medium: "warning", low: "secondary" } as const;

export default function DashboardPage() {
  const { user } = useAuth();
  const { data, loading, error, reload } = useApi<Dashboard>("/dashboard");

  if (loading && !data) {
    return (
      <div className="space-y-6 p-6 lg:p-8">
        <Skeleton className="h-10 w-72" />
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-28" />
          ))}
        </div>
        <Skeleton className="h-72" />
      </div>
    );
  }
  if (error || !data) {
    return (
      <div className="p-8">
        <p className="text-red-400">Could not load dashboard: {error}</p>
        <Button className="mt-3" variant="outline" onClick={reload}>
          Retry
        </Button>
      </div>
    );
  }

  const stats = [
    { label: "Conversations", value: data.counts.conversations, icon: MessageSquare, href: "/assistant", color: "from-violet-500 to-fuchsia-500" },
    { label: "Documents", value: data.counts.documents, icon: FileText, href: "/documents", color: "from-sky-500 to-indigo-500" },
    { label: "Notes", value: data.counts.notes, icon: BookMarked, href: "/knowledge", color: "from-emerald-500 to-teal-500" },
    {
      label: "Tasks done",
      value: `${data.counts.tasks_done}/${data.counts.tasks_total}`,
      icon: CheckCircle2,
      href: "/tasks",
      color: "from-amber-500 to-orange-500",
    },
  ];
  const daily = data.productivity.daily_created;
  const maxDaily = Math.max(1, ...daily.map((d) => d.count));

  return (
    <div className="space-y-6 p-6 lg:p-8">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">
            {greeting()}, <span className="gradient-text">{user?.full_name?.split(" ")[0] || "there"}</span>
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">Here&apos;s what&apos;s happening in your workspace.</p>
        </div>
        <div className="flex gap-2">
          <Button asChild variant="outline">
            <Link href="/documents">
              <Plus /> Upload document
            </Link>
          </Button>
          <Button asChild variant="gradient">
            <Link href="/assistant">
              <MessageSquare /> Ask NEXUS
            </Link>
          </Button>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {stats.map(({ label, value, icon: Icon, href, color }) => (
          <Link key={label} href={href}>
            <Card className="group relative overflow-hidden p-5 transition-all hover:-translate-y-0.5 hover:border-primary/40">
              <div className={`absolute -right-6 -top-6 size-24 rounded-full bg-gradient-to-br ${color} opacity-20 blur-2xl transition-opacity group-hover:opacity-40`} />
              <div className="flex items-center justify-between">
                <p className="text-sm text-muted-foreground">{label}</p>
                <div className={`grid size-9 place-items-center rounded-lg bg-gradient-to-br ${color} text-white`}>
                  <Icon className="size-4" />
                </div>
              </div>
              <p className="mt-3 text-3xl font-semibold">{value}</p>
            </Card>
          </Link>
        ))}
      </div>

      <div className="grid gap-4 xl:grid-cols-3">
        <Card className="xl:col-span-2">
          <CardHeader>
            <CardTitle>Productivity</CardTitle>
            <CardDescription>Tasks created in the last 7 days</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="flex h-40 items-end gap-3">
              {daily.map((d) => (
                <div key={d.date} className="flex flex-1 flex-col items-center gap-2">
                  <span className="text-xs text-muted-foreground">{d.count}</span>
                  <div
                    className="w-full rounded-t-md bg-gradient-to-t from-violet-600 to-sky-400 transition-all"
                    style={{ height: `${(d.count / maxDaily) * 100}%`, minHeight: 4 }}
                  />
                  <span className="text-xs text-muted-foreground">
                    {new Date(d.date + "T00:00").toLocaleDateString(undefined, { weekday: "short" })}
                  </span>
                </div>
              ))}
            </div>
            <div className="mt-6 grid gap-4 sm:grid-cols-3">
              <div>
                <p className="text-xs text-muted-foreground">Completion rate</p>
                <p className="text-xl font-semibold">{Math.round(data.productivity.completion_rate * 100)}%</p>
                <Progress value={data.productivity.completion_rate * 100} className="mt-2" />
              </div>
              <div>
                <p className="text-xs text-muted-foreground">In progress</p>
                <p className="text-xl font-semibold">{data.productivity.in_progress_tasks}</p>
              </div>
              <div>
                <p className="text-xs text-muted-foreground">Overdue</p>
                <p className="flex items-center gap-1 text-xl font-semibold">
                  {data.productivity.overdue_tasks}
                  {data.productivity.overdue_tasks > 0 && <AlertTriangle className="size-4 text-amber-500" />}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Lightbulb className="size-4 text-amber-400" /> AI insights
            </CardTitle>
            <CardDescription>Personalized suggestions</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {data.insights.map((tip) => (
              <div key={tip} className="rounded-lg border bg-muted/40 p-3 text-sm">
                {tip}
              </div>
            ))}
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle>Pending tasks</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {data.pending_tasks.length === 0 && <p className="text-sm text-muted-foreground">Nothing pending 🎉</p>}
            {data.pending_tasks.map((t) => (
              <Link key={t.id} href="/tasks" className="flex items-center justify-between rounded-md px-2 py-1.5 hover:bg-muted">
                <span className="truncate text-sm">{t.title}</span>
                <Badge variant={PRIORITY_VARIANT[t.priority]}>{t.priority}</Badge>
              </Link>
            ))}
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Recent documents</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {data.recent_documents.length === 0 && <p className="text-sm text-muted-foreground">No documents yet.</p>}
            {data.recent_documents.map((d) => (
              <Link key={d.id} href={`/documents/${d.id}`} className="flex items-center justify-between rounded-md px-2 py-1.5 hover:bg-muted">
                <span className="flex min-w-0 items-center gap-2 text-sm">
                  <FileText className="size-4 shrink-0 text-sky-400" />
                  <span className="truncate">{d.title}</span>
                </span>
                <ArrowRight className="size-4 text-muted-foreground" />
              </Link>
            ))}
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <GraduationCap className="size-4 text-violet-400" /> Learning
            </CardTitle>
          </CardHeader>
          <CardContent className="grid grid-cols-2 gap-3 text-sm">
            <div className="rounded-lg bg-muted/50 p-3">
              <p className="text-muted-foreground">Flashcards</p>
              <p className="text-lg font-semibold">{data.learning.total_flashcards}</p>
            </div>
            <div className="rounded-lg bg-muted/50 p-3">
              <p className="text-muted-foreground">Quizzes</p>
              <p className="text-lg font-semibold">{data.learning.total_quizzes}</p>
            </div>
            <div className="rounded-lg bg-muted/50 p-3">
              <p className="text-muted-foreground">Study minutes</p>
              <p className="text-lg font-semibold">{data.learning.total_minutes}</p>
            </div>
            <div className="rounded-lg bg-muted/50 p-3">
              <p className="text-muted-foreground">Avg. score</p>
              <p className="text-lg font-semibold">{Math.round(data.learning.average_score * 100)}%</p>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
