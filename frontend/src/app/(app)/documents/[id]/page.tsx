"use client";
import * as React from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft, Send, FileText, ListChecks, Layers, GraduationCap, Trash2, Quote } from "lucide-react";
import { api } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import type { Citation, DocumentItem, Quiz, Flashcard } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/misc";
import { Markdown } from "@/components/markdown";
import { useToast } from "@/components/ui/toast";
import { cn, formatBytes, formatDate } from "@/lib/utils";
import { GeneratedBy } from "@/components/generated-by";

interface QA {
  question: string;
  answer: string;
  citations: Citation[];
}

export default function DocumentDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const toast = useToast();
  const { data: doc, loading, error } = useApi<DocumentItem>(`/documents/${id}`);
  const [question, setQuestion] = React.useState("");
  const [asking, setAsking] = React.useState(false);
  const [history, setHistory] = React.useState<QA[]>([]);
  const [tab, setTab] = React.useState<"summary" | "chunks">("summary");
  const [highlight, setHighlight] = React.useState<number | null>(null);
  const [busy, setBusy] = React.useState<"quiz" | "cards" | null>(null);

  async function ask(e: React.FormEvent) {
    e.preventDefault();
    const q = question.trim();
    if (!q) return;
    setAsking(true);
    try {
      const res = await api.post<{ answer: string; citations: Citation[] }>(`/documents/${id}/ask`, { question: q, top_k: 4 });
      setHistory((h) => [{ question: q, answer: res.answer, citations: res.citations }, ...h]);
      setQuestion("");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Question failed", "error");
    } finally {
      setAsking(false);
    }
  }

  function showChunk(chunkId: number) {
    setTab("chunks");
    setHighlight(chunkId);
    setTimeout(() => document.getElementById(`chunk-${chunkId}`)?.scrollIntoView({ behavior: "smooth", block: "center" }), 50);
  }

  async function makeQuiz() {
    if (!doc) return;
    setBusy("quiz");
    try {
      const quiz = await api.post<Quiz>("/learning/quizzes", { title: `Quiz: ${doc.original_name}`, document_id: doc.id, num_questions: 5 });
      toast(`Quiz created with ${quiz.questions.length} questions`);
      router.push(`/learning?tab=quizzes&quiz=${quiz.id}`);
    } catch (err) {
      toast(err instanceof Error ? err.message : "Quiz generation failed", "error");
    } finally {
      setBusy(null);
    }
  }

  async function makeFlashcards() {
    if (!doc) return;
    setBusy("cards");
    try {
      const cards = await api.post<Flashcard[]>("/learning/flashcards/generate", { document_id: doc.id, count: 8 });
      toast(`${cards.length} flashcards created`);
      router.push("/learning?tab=flashcards");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Flashcard generation failed", "error");
    } finally {
      setBusy(null);
    }
  }

  async function remove() {
    if (!doc || !confirm(`Delete "${doc.original_name}"?`)) return;
    await api.del(`/documents/${doc.id}`);
    toast("Document deleted");
    router.push("/documents");
  }

  if (loading) {
    return (
      <div className="space-y-4 p-6 lg:p-8">
        <Skeleton className="h-8 w-80" />
        <Skeleton className="h-64" />
      </div>
    );
  }
  if (error || !doc) {
    return (
      <div className="p-8">
        <p className="text-red-400">{error ?? "Document not found"}</p>
        <Button asChild variant="outline" className="mt-3">
          <Link href="/documents">Back to documents</Link>
        </Button>
      </div>
    );
  }

  return (
    <div className="p-6 lg:p-8">
      <Link href="/documents" className="mb-4 inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground">
        <ArrowLeft className="size-4" /> All documents
      </Link>
      <div className="mb-6 flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex items-center gap-3">
          <div className="grid size-12 place-items-center rounded-xl bg-sky-500/15 text-sky-400">
            <FileText className="size-6" />
          </div>
          <div>
            <h1 className="text-xl font-semibold">{doc.original_name}</h1>
            <p className="text-sm text-muted-foreground">
              {formatBytes(doc.size)} · {doc.page_count} pages · {doc.char_count.toLocaleString()} chars ·{" "}
              {doc.chunks?.length ?? 0} chunks · {formatDate(doc.created_at)}
            </p>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" onClick={makeQuiz} loading={busy === "quiz"} disabled={doc.status !== "ready"}>
            <GraduationCap /> Generate quiz
          </Button>
          <Button variant="outline" onClick={makeFlashcards} loading={busy === "cards"} disabled={doc.status !== "ready"}>
            <Layers /> Flashcards
          </Button>
          <Button variant="ghost" onClick={remove} aria-label="Delete document">
            <Trash2 className="text-red-400" />
          </Button>
        </div>
      </div>

      <div className="grid gap-6 xl:grid-cols-5">
        <div className="space-y-4 xl:col-span-3">
          <Card>
            <CardHeader>
              <CardTitle>Ask this document</CardTitle>
            </CardHeader>
            <CardContent>
              <form onSubmit={ask} className="flex gap-2">
                <Input
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  placeholder="e.g. What are the main conclusions?"
                  disabled={doc.status !== "ready"}
                />
                <Button type="submit" variant="gradient" loading={asking} disabled={!question.trim()}>
                  <Send /> Ask
                </Button>
              </form>
              {doc.status !== "ready" && <p className="mt-2 text-sm text-amber-500">Document is {doc.status}: {doc.error}</p>}
            </CardContent>
          </Card>

          {history.map((qa, i) => (
            <Card key={i} className="animate-fade-in">
              <CardContent className="space-y-3 p-5">
                <p className="font-medium">Q: {qa.question}</p>
                <Markdown>{qa.answer}</Markdown>
                {qa.citations.length > 0 && (
                  <div className="space-y-2 border-t pt-3">
                    <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Sources</p>
                    {qa.citations.map((c, ci) => (
                      <button
                        key={c.chunk_id}
                        onClick={() => showChunk(c.chunk_id)}
                        className="flex w-full gap-2 rounded-lg border bg-muted/30 p-2 text-left text-xs hover:border-primary/50"
                      >
                        <Quote className="size-3 shrink-0 text-violet-400" />
                        <span>
                          <b>
                            [{ci + 1}] Page {c.page ?? "?"}
                          </b>{" "}
                          — {c.snippet}…
                        </span>
                      </button>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          ))}
        </div>

        <Card className="xl:col-span-2">
          <div className="flex border-b">
            {(["summary", "chunks"] as const).map((t) => (
              <button
                key={t}
                onClick={() => setTab(t)}
                className={cn(
                  "flex-1 px-4 py-3 text-sm font-medium capitalize",
                  tab === t ? "border-b-2 border-primary text-foreground" : "text-muted-foreground",
                )}
              >
                {t === "summary" ? <ListChecks className="mr-1 inline size-4" /> : <Layers className="mr-1 inline size-4" />}
                {t}
              </button>
            ))}
          </div>
          <div className="scrollbar-thin max-h-[70vh] overflow-y-auto p-5">
            {tab === "summary" ? (
              <div className="space-y-4">
                <GeneratedBy meta={doc.summary} />
                <p className="text-sm leading-relaxed">{doc.summary.summary || "No summary."}</p>
                {(doc.summary.key_points?.length ?? 0) > 0 && (
                  <div>
                    <p className="mb-2 text-xs font-medium uppercase tracking-wide text-muted-foreground">Key points</p>
                    <ul className="space-y-2">
                      {doc.summary.key_points!.map((p, i) => (
                        <li key={i} className="flex gap-2 text-sm">
                          <span className="mt-1.5 size-1.5 shrink-0 rounded-full bg-violet-400" />
                          {p}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            ) : (
              <div className="space-y-3">
                {doc.chunks?.map((c) => (
                  <div
                    key={c.id}
                    id={`chunk-${c.id}`}
                    className={cn("rounded-lg border p-3 text-xs leading-relaxed", highlight === c.id && "border-primary bg-primary/10")}
                  >
                    <div className="mb-1 flex gap-2">
                      <Badge variant="secondary">#{c.index}</Badge>
                      <Badge variant="outline">p.{c.page_start}{c.page_end !== c.page_start ? `–${c.page_end}` : ""}</Badge>
                    </div>
                    {c.content}
                  </div>
                ))}
              </div>
            )}
          </div>
        </Card>
      </div>
    </div>
  );
}
