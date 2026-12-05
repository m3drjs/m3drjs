"use client";
import * as React from "react";
import {
  GraduationCap,
  Layers,
  CalendarDays,
  TrendingUp,
  Plus,
  Trash2,
  CheckCircle2,
  XCircle,
  RotateCcw,
  Play,
  Sparkles,
  Clock,
} from "lucide-react";
import { api } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import type { DocumentItem, Flashcard, LearningProgress, Quiz, StudyPlan } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Input, Label, Select, Textarea } from "@/components/ui/input";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { EmptyState, PageHeader, Progress } from "@/components/ui/misc";
import { useToast } from "@/components/ui/toast";
import { cn, formatDate, timeAgo } from "@/lib/utils";
import { GeneratedBy, generatedSuffix } from "@/components/generated-by";

type Tab = "quizzes" | "flashcards" | "plans" | "progress";

const TABS: { id: Tab; label: string; icon: typeof GraduationCap }[] = [
  { id: "quizzes", label: "Quizzes", icon: GraduationCap },
  { id: "flashcards", label: "Flashcards", icon: Layers },
  { id: "plans", label: "Study plans", icon: CalendarDays },
  { id: "progress", label: "Progress", icon: TrendingUp },
];

export default function LearningPage() {
  const [tab, setTab] = React.useState<Tab>("quizzes");
  const [initialQuiz, setInitialQuiz] = React.useState<number | null>(null);

  React.useEffect(() => {
    const p = new URLSearchParams(window.location.search);
    const t = p.get("tab") as Tab | null;
    if (t && TABS.some((x) => x.id === t)) setTab(t);
    const q = p.get("quiz");
    if (q) setInitialQuiz(Number(q));
  }, []);

  return (
    <div className="p-6 lg:p-8">
      <PageHeader title="AI Learning Studio" description="Turn your documents and notes into quizzes, flashcards and study plans." />
      <div className="mb-6 flex gap-1 overflow-x-auto rounded-xl border bg-card/40 p-1">
        {TABS.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => setTab(id)}
            className={cn(
              "flex flex-1 items-center justify-center gap-2 whitespace-nowrap rounded-lg px-4 py-2 text-sm font-medium transition-colors",
              tab === id ? "bg-gradient-to-r from-violet-600/30 to-indigo-500/20 text-foreground" : "text-muted-foreground hover:text-foreground",
            )}
          >
            <Icon className="size-4" /> {label}
          </button>
        ))}
      </div>
      {tab === "quizzes" && <QuizzesTab initialQuiz={initialQuiz} />}
      {tab === "flashcards" && <FlashcardsTab />}
      {tab === "plans" && <PlansTab />}
      {tab === "progress" && <ProgressTab />}
    </div>
  );
}

/* ------------------------------ Source picker ------------------------------ */
function SourcePicker({
  docId,
  setDocId,
  text,
  setText,
}: {
  docId: string;
  setDocId: (v: string) => void;
  text: string;
  setText: (v: string) => void;
}) {
  const { data: docs } = useApi<DocumentItem[]>("/documents?page_size=100");
  const ready = (docs ?? []).filter((d) => d.status === "ready");
  return (
    <div className="space-y-3">
      <div className="space-y-2">
        <Label htmlFor="src-doc">From a document</Label>
        <Select id="src-doc" value={docId} onChange={(e) => setDocId(e.target.value)}>
          <option value="">— Paste text instead —</option>
          {ready.map((d) => (
            <option key={d.id} value={d.id}>
              {d.original_name}
            </option>
          ))}
        </Select>
      </div>
      {!docId && (
        <div className="space-y-2">
          <Label htmlFor="src-text">Source text</Label>
          <Textarea id="src-text" rows={6} value={text} onChange={(e) => setText(e.target.value)} placeholder="Paste study material here…" />
        </div>
      )}
    </div>
  );
}

/* --------------------------------- Quizzes -------------------------------- */
function QuizzesTab({ initialQuiz }: { initialQuiz: number | null }) {
  const toast = useToast();
  const { data: quizzes, reload } = useApi<Quiz[]>("/learning/quizzes");
  const [open, setOpen] = React.useState(false);
  const [title, setTitle] = React.useState("");
  const [docId, setDocId] = React.useState("");
  const [text, setText] = React.useState("");
  const [num, setNum] = React.useState(5);
  const [busy, setBusy] = React.useState(false);
  const [active, setActive] = React.useState<Quiz | null>(null);

  React.useEffect(() => {
    if (initialQuiz && quizzes) {
      const q = quizzes.find((x) => x.id === initialQuiz);
      if (q) setActive(q);
    }
  }, [initialQuiz, quizzes]);

  async function generate() {
    setBusy(true);
    try {
      const quiz = await api.post<Quiz>("/learning/quizzes", {
        title: title.trim() || "Untitled quiz",
        document_id: docId ? Number(docId) : null,
        text: docId ? null : text,
        num_questions: num,
      });
      toast(`Generated ${quiz.questions.length} questions${generatedSuffix(quiz.meta)}`);
      setOpen(false);
      setTitle("");
      setText("");
      reload();
      setActive(quiz);
    } catch (e) {
      toast(e instanceof Error ? e.message : "Generation failed", "error");
    } finally {
      setBusy(false);
    }
  }

  async function remove(q: Quiz) {
    if (!confirm(`Delete "${q.title}"?`)) return;
    await api.del(`/learning/quizzes/${q.id}`);
    reload();
  }

  if (active) return <QuizPlayer quiz={active} onExit={() => setActive(null)} />;

  return (
    <>
      <div className="mb-4 flex justify-end">
        <Button variant="gradient" onClick={() => setOpen(true)}>
          <Sparkles /> Generate quiz
        </Button>
      </div>
      {quizzes?.length === 0 ? (
        <EmptyState icon={GraduationCap} title="No quizzes yet" description="Generate one from a document or any text." />
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {quizzes?.map((q) => (
            <Card key={q.id} className="group p-5">
              <div className="flex items-start justify-between gap-2">
                <p className="font-medium">{q.title}</p>
                <button aria-label="Delete quiz" onClick={() => remove(q)} className="opacity-0 group-hover:opacity-100">
                  <Trash2 className="size-4 text-muted-foreground hover:text-red-400" />
                </button>
              </div>
              <div className="mt-1 flex flex-wrap items-center gap-2 text-sm text-muted-foreground">
                <span>
                  {q.questions.length} questions · {timeAgo(q.created_at)}
                </span>
                <GeneratedBy meta={q.meta} />
              </div>
              <Button className="mt-4 w-full" variant="outline" onClick={() => setActive(q)}>
                <Play /> Take quiz
              </Button>
            </Card>
          ))}
        </div>
      )}
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Generate a quiz</DialogTitle>
            <DialogDescription>Multiple-choice questions are created from your material.</DialogDescription>
          </DialogHeader>
          <div className="space-y-3">
            <div className="space-y-2">
              <Label htmlFor="q-title">Title</Label>
              <Input id="q-title" value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Chapter 3 review" />
            </div>
            <SourcePicker docId={docId} setDocId={setDocId} text={text} setText={setText} />
            <div className="space-y-2">
              <Label htmlFor="q-num">Number of questions: {num}</Label>
              <input id="q-num" type="range" min={1} max={15} value={num} onChange={(e) => setNum(Number(e.target.value))} className="w-full accent-violet-500" />
            </div>
          </div>
          <DialogFooter>
            <Button variant="gradient" onClick={generate} loading={busy} disabled={!docId && !text.trim()}>
              Generate
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}

interface QuizResult {
  score: number;
  correct: number;
  total: number;
  results: { index: number; correct: boolean; answer_index: number; explanation: string }[];
}

function QuizPlayer({ quiz, onExit }: { quiz: Quiz; onExit: () => void }) {
  const toast = useToast();
  const [answers, setAnswers] = React.useState<number[]>(() => quiz.questions.map(() => -1));
  const [result, setResult] = React.useState<QuizResult | null>(null);
  const [busy, setBusy] = React.useState(false);

  async function submit() {
    setBusy(true);
    try {
      setResult(await api.post<QuizResult>(`/learning/quizzes/${quiz.id}/submit`, { answers }));
    } catch (e) {
      toast(e instanceof Error ? e.message : "Submit failed", "error");
    } finally {
      setBusy(false);
    }
  }

  const answered = answers.filter((a) => a >= 0).length;

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <div className="flex items-center justify-between">
        <Button variant="ghost" onClick={onExit}>
          ← Back to quizzes
        </Button>
        <p className="text-sm text-muted-foreground">
          {answered}/{quiz.questions.length} answered
        </p>
      </div>
      <h2 className="text-xl font-semibold">{quiz.title}</h2>
      {result && (
        <Card className="border-primary/40 bg-primary/5 p-5">
          <p className="text-sm text-muted-foreground">Your score</p>
          <p className="text-3xl font-semibold gradient-text">
            {Math.round(result.score * 100)}% <span className="text-base text-muted-foreground">({result.correct}/{result.total})</span>
          </p>
          <Progress value={result.score * 100} className="mt-3" />
        </Card>
      )}
      {quiz.questions.map((q, qi) => {
        const r = result?.results[qi];
        return (
          <Card key={qi} className="p-5">
            <p className="mb-3 font-medium">
              {qi + 1}. {q.question}
            </p>
            <div className="grid gap-2 sm:grid-cols-2">
              {q.options.map((opt, oi) => {
                const selected = answers[qi] === oi;
                const isCorrect = r && oi === r.answer_index;
                const isWrong = r && selected && !r.correct;
                return (
                  <button
                    key={oi}
                    disabled={!!result}
                    onClick={() => setAnswers((a) => a.map((x, i) => (i === qi ? oi : x)))}
                    className={cn(
                      "flex items-center gap-2 rounded-lg border px-3 py-2 text-left text-sm transition-colors",
                      selected && !result && "border-primary bg-primary/10",
                      !result && "hover:border-primary/50",
                      isCorrect && "border-emerald-500 bg-emerald-500/10",
                      isWrong && "border-red-500 bg-red-500/10",
                    )}
                  >
                    {isCorrect ? <CheckCircle2 className="size-4 text-emerald-500" /> : isWrong ? <XCircle className="size-4 text-red-500" /> : <span className="size-4 rounded-full border" />}
                    {opt}
                  </button>
                );
              })}
            </div>
            {r && <p className="mt-3 text-sm text-muted-foreground">{r.explanation}</p>}
          </Card>
        );
      })}
      <div className="flex justify-end gap-2">
        {result ? (
          <Button
            variant="outline"
            onClick={() => {
              setResult(null);
              setAnswers(quiz.questions.map(() => -1));
            }}
          >
            <RotateCcw /> Retake
          </Button>
        ) : (
          <Button variant="gradient" onClick={submit} loading={busy} disabled={answered === 0}>
            Submit answers
          </Button>
        )}
      </div>
    </div>
  );
}

/* -------------------------------- Flashcards ------------------------------- */
function FlashcardsTab() {
  const toast = useToast();
  const { data: cards, reload } = useApi<Flashcard[]>("/learning/flashcards");
  const [genOpen, setGenOpen] = React.useState(false);
  const [newOpen, setNewOpen] = React.useState(false);
  const [docId, setDocId] = React.useState("");
  const [text, setText] = React.useState("");
  const [count, setCount] = React.useState(8);
  const [front, setFront] = React.useState("");
  const [back, setBack] = React.useState("");
  const [busy, setBusy] = React.useState(false);
  const [studying, setStudying] = React.useState(false);

  async function generate() {
    setBusy(true);
    try {
      const res = await api.post<Flashcard[]>("/learning/flashcards/generate", {
        document_id: docId ? Number(docId) : null,
        text: docId ? null : text,
        count,
      });
      toast(`${res.length} flashcards created${generatedSuffix(res[0]?.meta)}`);
      setGenOpen(false);
      reload();
    } catch (e) {
      toast(e instanceof Error ? e.message : "Generation failed", "error");
    } finally {
      setBusy(false);
    }
  }

  async function create(e: React.FormEvent) {
    e.preventDefault();
    await api.post("/learning/flashcards", { front, back });
    setFront("");
    setBack("");
    setNewOpen(false);
    toast("Flashcard added");
    reload();
  }

  async function remove(c: Flashcard) {
    await api.del(`/learning/flashcards/${c.id}`);
    reload();
  }

  if (studying && cards?.length) return <StudyMode cards={cards} onExit={() => { setStudying(false); reload(); }} />;

  return (
    <>
      <div className="mb-4 flex flex-wrap justify-end gap-2">
        <Button variant="outline" onClick={() => setNewOpen(true)}>
          <Plus /> Add card
        </Button>
        <Button variant="outline" onClick={() => setGenOpen(true)}>
          <Sparkles /> Generate
        </Button>
        <Button variant="gradient" disabled={!cards?.length} onClick={() => setStudying(true)}>
          <Play /> Study ({cards?.length ?? 0})
        </Button>
      </div>
      {cards?.length === 0 ? (
        <EmptyState icon={Layers} title="No flashcards yet" description="Generate cards from a document or add your own." />
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {cards?.map((c) => (
            <Card key={c.id} className="group p-5">
              <div className="flex justify-between gap-2">
                <p className="text-sm">{c.front}</p>
                <button aria-label="Delete flashcard" onClick={() => remove(c)} className="opacity-0 group-hover:opacity-100">
                  <Trash2 className="size-4 text-muted-foreground hover:text-red-400" />
                </button>
              </div>
              <p className="mt-3 border-t pt-3 text-sm font-medium text-violet-400">{c.back}</p>
              <div className="mt-3 flex gap-2 text-xs text-muted-foreground">
                <Badge variant="secondary">ease {c.ease.toFixed(2)}</Badge>
                <GeneratedBy meta={c.meta} />
                {c.last_reviewed && <span>reviewed {timeAgo(c.last_reviewed)}</span>}
              </div>
            </Card>
          ))}
        </div>
      )}
      <Dialog open={genOpen} onOpenChange={setGenOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Generate flashcards</DialogTitle>
          </DialogHeader>
          <SourcePicker docId={docId} setDocId={setDocId} text={text} setText={setText} />
          <div className="space-y-2">
            <Label htmlFor="fc-count">Cards: {count}</Label>
            <input id="fc-count" type="range" min={1} max={20} value={count} onChange={(e) => setCount(Number(e.target.value))} className="w-full accent-violet-500" />
          </div>
          <DialogFooter>
            <Button variant="gradient" onClick={generate} loading={busy} disabled={!docId && !text.trim()}>
              Generate
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
      <Dialog open={newOpen} onOpenChange={setNewOpen}>
        <DialogContent>
          <form onSubmit={create} className="space-y-4">
            <DialogHeader>
              <DialogTitle>New flashcard</DialogTitle>
            </DialogHeader>
            <div className="space-y-2">
              <Label htmlFor="fc-front">Front</Label>
              <Textarea id="fc-front" value={front} onChange={(e) => setFront(e.target.value)} required />
            </div>
            <div className="space-y-2">
              <Label htmlFor="fc-back">Back</Label>
              <Textarea id="fc-back" value={back} onChange={(e) => setBack(e.target.value)} required />
            </div>
            <DialogFooter>
              <Button type="submit" variant="gradient" disabled={!front.trim() || !back.trim()}>
                Add card
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>
    </>
  );
}

function StudyMode({ cards, onExit }: { cards: Flashcard[]; onExit: () => void }) {
  const [i, setI] = React.useState(0);
  const [flipped, setFlipped] = React.useState(false);
  const [done, setDone] = React.useState(0);
  const card = cards[i];
  const finished = done >= cards.length;

  async function rate(rating: number) {
    await api.post(`/learning/flashcards/${card.id}/review`, { rating });
    setDone((d) => d + 1);
    setFlipped(false);
    setI((x) => Math.min(x + 1, cards.length - 1));
  }

  return (
    <div className="mx-auto max-w-xl space-y-4">
      <div className="flex items-center justify-between">
        <Button variant="ghost" onClick={onExit}>
          ← Exit study
        </Button>
        <span className="text-sm text-muted-foreground">
          {Math.min(done, cards.length)}/{cards.length}
        </span>
      </div>
      <Progress value={(done / cards.length) * 100} />
      {finished ? (
        <Card className="p-10 text-center">
          <CheckCircle2 className="mx-auto size-10 text-emerald-500" />
          <p className="mt-3 text-lg font-semibold">Session complete!</p>
          <p className="text-sm text-muted-foreground">You reviewed {cards.length} cards.</p>
          <Button className="mt-4" variant="gradient" onClick={onExit}>
            Done
          </Button>
        </Card>
      ) : (
        <>
          <button
            onClick={() => setFlipped((f) => !f)}
            className="flex min-h-[260px] w-full items-center justify-center rounded-2xl border bg-gradient-to-br from-card to-muted/40 p-8 text-center shadow-xl transition-transform hover:scale-[1.01]"
          >
            <div>
              <p className="mb-3 text-xs uppercase tracking-wide text-muted-foreground">{flipped ? "Answer" : "Question"}</p>
              <p className={cn("text-lg", flipped && "text-2xl font-semibold gradient-text")}>{flipped ? card.back : card.front}</p>
              {!flipped && <p className="mt-6 text-xs text-muted-foreground">Click to reveal</p>}
            </div>
          </button>
          {flipped && (
            <div className="grid grid-cols-4 gap-2">
              {[
                { r: 0, l: "Again", c: "border-red-500/50 hover:bg-red-500/10" },
                { r: 1, l: "Hard", c: "border-amber-500/50 hover:bg-amber-500/10" },
                { r: 2, l: "Good", c: "border-sky-500/50 hover:bg-sky-500/10" },
                { r: 3, l: "Easy", c: "border-emerald-500/50 hover:bg-emerald-500/10" },
              ].map((b) => (
                <button key={b.r} onClick={() => rate(b.r)} className={cn("rounded-lg border py-2 text-sm font-medium", b.c)}>
                  {b.l}
                </button>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}

/* ------------------------------- Study plans ------------------------------- */
function PlansTab() {
  const toast = useToast();
  const { data: plans, reload } = useApi<StudyPlan[]>("/learning/study-plans");
  const [open, setOpen] = React.useState(false);
  const [title, setTitle] = React.useState("");
  const [goal, setGoal] = React.useState("");
  const [days, setDays] = React.useState(7);
  const [planDoc, setPlanDoc] = React.useState("");
  const { data: docs } = useApi<DocumentItem[]>("/documents?page_size=100");
  const [busy, setBusy] = React.useState(false);
  const [logging, setLogging] = React.useState<{ plan: StudyPlan; day: number; minutes: number } | null>(null);
  const [score, setScore] = React.useState(80);

  async function create() {
    setBusy(true);
    try {
      const plan = await api.post<StudyPlan>("/learning/study-plans", {
        title: title.trim() || "My study plan",
        goal,
        days,
        document_id: planDoc ? Number(planDoc) : null,
      });
      toast(`Study plan created${generatedSuffix(plan.meta)}`);
      setOpen(false);
      setTitle("");
      setGoal("");
      reload();
    } catch (e) {
      toast(e instanceof Error ? e.message : "Failed", "error");
    } finally {
      setBusy(false);
    }
  }

  async function logSession() {
    if (!logging) return;
    await api.post("/learning/sessions", {
      study_plan_id: logging.plan.id,
      duration_minutes: logging.minutes,
      score: score / 100,
      note: `${logging.plan.title} — day ${logging.day}`,
    });
    toast("Session logged");
    setLogging(null);
  }

  async function remove(p: StudyPlan) {
    if (!confirm(`Delete "${p.title}"?`)) return;
    await api.del(`/learning/study-plans/${p.id}`);
    reload();
  }

  return (
    <>
      <div className="mb-4 flex justify-end">
        <Button variant="gradient" onClick={() => setOpen(true)}>
          <Plus /> New study plan
        </Button>
      </div>
      {plans?.length === 0 ? (
        <EmptyState icon={CalendarDays} title="No study plans yet" description="Create a day-by-day plan toward a learning goal." />
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          {plans?.map((p) => (
            <Card key={p.id}>
              <CardHeader className="flex-row items-start justify-between">
                <div>
                  <CardTitle>{p.title}</CardTitle>
                  <CardDescription>{p.goal || "No goal set"} · created {formatDate(p.created_at)}</CardDescription>
                  <GeneratedBy meta={p.meta} className="mt-2" />
                </div>
                <button aria-label="Delete plan" onClick={() => remove(p)}>
                  <Trash2 className="size-4 text-muted-foreground hover:text-red-400" />
                </button>
              </CardHeader>
              <CardContent className="space-y-2">
                {p.schedule.map((s) => (
                  <div key={s.day} className="rounded-lg border bg-muted/20 px-3 py-2 text-sm">
                    <div className="flex items-center gap-3">
                      <Badge>Day {s.day}</Badge>
                      <span className="flex-1">{s.focus}</span>
                      <span className="flex items-center gap-1 text-xs text-muted-foreground">
                        <Clock className="size-3" /> {s.minutes}m
                      </span>
                      <Button size="sm" variant="ghost" onClick={() => setLogging({ plan: p, day: s.day, minutes: s.minutes })}>
                        Log
                      </Button>
                    </div>
                    {!!s.tasks?.length && (
                      <ul className="mt-1.5 list-disc space-y-0.5 pl-[4.5rem] text-xs text-muted-foreground">
                        {s.tasks.map((t, i) => (
                          <li key={i}>{t}</li>
                        ))}
                      </ul>
                    )}
                  </div>
                ))}
              </CardContent>
            </Card>
          ))}
        </div>
      )}
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>New study plan</DialogTitle>
          </DialogHeader>
          <div className="space-y-3">
            <div className="space-y-2">
              <Label htmlFor="sp-title">Title</Label>
              <Input id="sp-title" value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Master linear algebra" />
            </div>
            <div className="space-y-2">
              <Label htmlFor="sp-goal">Goal</Label>
              <Textarea id="sp-goal" value={goal} onChange={(e) => setGoal(e.target.value)} placeholder="Pass the final exam with 90%+" />
            </div>
            <div className="space-y-2">
              <Label htmlFor="sp-doc">Based on a document (optional)</Label>
              <Select id="sp-doc" value={planDoc} onChange={(e) => setPlanDoc(e.target.value)}>
                <option value="">— General plan —</option>
                {(docs ?? [])
                  .filter((d) => d.status === "ready")
                  .map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.original_name}
                    </option>
                  ))}
              </Select>
            </div>
            <div className="space-y-2">
              <Label htmlFor="sp-days">Duration: {days} days</Label>
              <input id="sp-days" type="range" min={1} max={30} value={days} onChange={(e) => setDays(Number(e.target.value))} className="w-full accent-violet-500" />
            </div>
          </div>
          <DialogFooter>
            <Button variant="gradient" onClick={create} loading={busy}>
              Create plan
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
      <Dialog open={!!logging} onOpenChange={(o) => !o && setLogging(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Log study session</DialogTitle>
            <DialogDescription>
              {logging?.plan.title} — day {logging?.day}
            </DialogDescription>
          </DialogHeader>
          {logging && (
            <div className="space-y-3">
              <div className="space-y-2">
                <Label htmlFor="ls-min">Minutes studied</Label>
                <Input id="ls-min" type="number" min={1} value={logging.minutes} onChange={(e) => setLogging({ ...logging, minutes: Number(e.target.value) })} />
              </div>
              <div className="space-y-2">
                <Label htmlFor="ls-score">Self-assessed mastery: {score}%</Label>
                <input id="ls-score" type="range" min={0} max={100} value={score} onChange={(e) => setScore(Number(e.target.value))} className="w-full accent-violet-500" />
              </div>
            </div>
          )}
          <DialogFooter>
            <Button variant="gradient" onClick={logSession}>
              Save session
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}

/* --------------------------------- Progress -------------------------------- */
interface Session {
  id: number;
  duration_minutes: number;
  score: number;
  note: string;
  created_at: string;
}

function ProgressTab() {
  const { data: p } = useApi<LearningProgress>("/learning/progress");
  const { data: sessions } = useApi<Session[]>("/learning/sessions");
  if (!p) return null;
  const stats = [
    { label: "Flashcards", value: p.total_flashcards },
    { label: "Quizzes", value: p.total_quizzes },
    { label: "Study plans", value: p.total_study_plans },
    { label: "Sessions", value: p.total_sessions },
    { label: "Minutes studied", value: p.total_minutes },
    { label: "Average score", value: `${Math.round(p.average_score * 100)}%` },
  ];
  return (
    <div className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {stats.map((s) => (
          <Card key={s.label} className="p-5">
            <p className="text-sm text-muted-foreground">{s.label}</p>
            <p className="mt-2 text-3xl font-semibold">{s.value}</p>
          </Card>
        ))}
      </div>
      <Card>
        <CardHeader>
          <CardTitle>Recent sessions</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          {sessions?.length === 0 && <p className="text-sm text-muted-foreground">No sessions yet — take a quiz or log a study plan day.</p>}
          {sessions?.map((s) => (
            <div key={s.id} className="flex items-center gap-3 rounded-lg border px-3 py-2 text-sm">
              <span className="flex-1 truncate">{s.note || "Study session"}</span>
              {s.duration_minutes > 0 && <span className="text-xs text-muted-foreground">{s.duration_minutes}m</span>}
              <Badge variant={s.score >= 0.7 ? "success" : s.score >= 0.4 ? "warning" : "destructive"}>{Math.round(s.score * 100)}%</Badge>
              <span className="text-xs text-muted-foreground">{timeAgo(s.created_at)}</span>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
