"use client";
import * as React from "react";
import { Plus, Calendar, Trash2, FolderKanban, BarChart3, KanbanSquare, AlertTriangle, GripVertical } from "lucide-react";
import { api } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import type { Priority, ProductivityReport, Project, Task, TaskStatus } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Input, Label, Select, Textarea } from "@/components/ui/input";
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { PageHeader, Progress } from "@/components/ui/misc";
import { useToast } from "@/components/ui/toast";
import { cn, formatDate } from "@/lib/utils";

interface Column {
  status: TaskStatus;
  label: string;
  tasks: Task[];
}

const PRIORITY_VARIANT = { high: "destructive", medium: "warning", low: "secondary" } as const;
const COLUMN_ACCENT: Record<TaskStatus, string> = {
  todo: "bg-slate-400",
  in_progress: "bg-sky-400",
  done: "bg-emerald-400",
};

export default function TasksPage() {
  const toast = useToast();
  const [view, setView] = React.useState<"board" | "report">("board");
  const [projectId, setProjectId] = React.useState<number | null>(null);
  const { data: projects, reload: reloadProjects } = useApi<Project[]>("/productivity/projects");
  const { data: board, setData: setBoard, reload } = useApi<Column[]>(
    `/productivity/board${projectId ? `?project_id=${projectId}` : ""}`,
  );
  const { data: report, reload: reloadReport } = useApi<ProductivityReport>(view === "report" ? "/productivity/report" : null);
  const [editing, setEditing] = React.useState<Partial<Task> | null>(null);
  const [saving, setSaving] = React.useState(false);
  const [projectDialog, setProjectDialog] = React.useState(false);
  const [projectName, setProjectName] = React.useState("");
  const [dragOver, setDragOver] = React.useState<TaskStatus | null>(null);

  const refresh = () => {
    reload();
    reloadProjects();
    if (view === "report") reloadReport();
  };

  async function saveTask() {
    if (!editing?.title?.trim()) {
      toast("Title is required", "error");
      return;
    }
    setSaving(true);
    const body = {
      title: editing.title,
      description: editing.description ?? "",
      status: editing.status ?? "todo",
      priority: editing.priority ?? "medium",
      due_date: editing.due_date || null,
      project_id: editing.project_id ?? null,
    };
    try {
      if (editing.id) await api.patch(`/productivity/tasks/${editing.id}`, body);
      else await api.post("/productivity/tasks", body);
      toast(editing.id ? "Task updated" : "Task created");
      setEditing(null);
      refresh();
    } catch (e) {
      toast(e instanceof Error ? e.message : "Save failed", "error");
    } finally {
      setSaving(false);
    }
  }

  async function deleteTask(t: Partial<Task>) {
    if (!t.id || !confirm(`Delete "${t.title}"?`)) return;
    await api.del(`/productivity/tasks/${t.id}`);
    toast("Task deleted");
    setEditing(null);
    refresh();
  }

  async function moveTask(taskId: number, status: TaskStatus) {
    if (!board) return;
    const task = board.flatMap((c) => c.tasks).find((t) => t.id === taskId);
    if (!task || task.status === status) return;
    // Optimistic update
    setBoard(
      board.map((c) => ({
        ...c,
        tasks: c.status === status ? [...c.tasks, { ...task, status }] : c.tasks.filter((t) => t.id !== taskId),
      })),
    );
    try {
      await api.patch(`/productivity/tasks/${taskId}`, { status });
      reloadProjects();
    } catch (e) {
      toast(e instanceof Error ? e.message : "Move failed", "error");
      reload();
    }
  }

  async function createProject(e: React.FormEvent) {
    e.preventDefault();
    if (!projectName.trim()) return;
    try {
      const p = await api.post<Project>("/productivity/projects", { name: projectName.trim() });
      setProjectName("");
      setProjectDialog(false);
      setProjectId(p.id);
      reloadProjects();
      toast("Project created");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Failed", "error");
    }
  }

  async function deleteProject() {
    const p = projects?.find((x) => x.id === projectId);
    if (!p || !confirm(`Delete project "${p.name}" and its ${p.task_count} task(s)?`)) return;
    await api.del(`/productivity/projects/${p.id}`);
    setProjectId(null);
    reloadProjects();
    toast("Project deleted");
  }

  const isOverdue = (t: Task) => t.due_date && t.status !== "done" && new Date(t.due_date + "T23:59") < new Date();

  return (
    <div className="p-6 lg:p-8">
      <PageHeader
        title="Productivity Manager"
        description="Plan projects, move tasks across the board, and track your progress."
        actions={
          <>
            <div className="flex rounded-lg border p-0.5">
              <Button size="sm" variant={view === "board" ? "secondary" : "ghost"} onClick={() => setView("board")}>
                <KanbanSquare /> Board
              </Button>
              <Button size="sm" variant={view === "report" ? "secondary" : "ghost"} onClick={() => setView("report")}>
                <BarChart3 /> Reports
              </Button>
            </div>
            <Button variant="gradient" onClick={() => setEditing({ status: "todo", priority: "medium", project_id: projectId })}>
              <Plus /> New task
            </Button>
          </>
        }
      />

      <div className="mb-5 flex flex-wrap items-center gap-2">
        <button onClick={() => setProjectId(null)}>
          <Badge variant={projectId === null ? "default" : "secondary"} className="px-3 py-1">
            All tasks
          </Badge>
        </button>
        {projects?.map((p) => (
          <button key={p.id} onClick={() => setProjectId(p.id)}>
            <Badge variant={projectId === p.id ? "default" : "secondary"} className="px-3 py-1">
              <span className="size-2 rounded-full" style={{ background: p.color }} /> {p.name} · {p.task_count}
            </Badge>
          </button>
        ))}
        <Button size="sm" variant="ghost" onClick={() => setProjectDialog(true)}>
          <FolderKanban /> New project
        </Button>
        {projectId && (
          <Button size="sm" variant="ghost" onClick={deleteProject}>
            <Trash2 className="text-red-400" /> Delete project
          </Button>
        )}
      </div>

      {view === "board" ? (
        <div className="grid gap-4 md:grid-cols-3">
          {board?.map((col) => (
            <div
              key={col.status}
              onDragOver={(e) => {
                e.preventDefault();
                setDragOver(col.status);
              }}
              onDragLeave={() => setDragOver(null)}
              onDrop={(e) => {
                e.preventDefault();
                setDragOver(null);
                const id = Number(e.dataTransfer.getData("text/plain"));
                if (id) moveTask(id, col.status);
              }}
              className={cn(
                "flex min-h-[400px] flex-col rounded-xl border bg-card/40 p-3 transition-colors",
                dragOver === col.status && "border-primary bg-primary/5",
              )}
            >
              <div className="mb-3 flex items-center gap-2 px-1">
                <span className={cn("size-2 rounded-full", COLUMN_ACCENT[col.status])} />
                <p className="text-sm font-semibold">{col.label}</p>
                <Badge variant="secondary">{col.tasks.length}</Badge>
                <button
                  className="ml-auto rounded p-1 text-muted-foreground hover:bg-muted hover:text-foreground"
                  aria-label={`Add task to ${col.label}`}
                  onClick={() => setEditing({ status: col.status, priority: "medium", project_id: projectId })}
                >
                  <Plus className="size-4" />
                </button>
              </div>
              <div className="flex-1 space-y-2">
                {col.tasks.map((t) => (
                  <div
                    key={t.id}
                    draggable
                    onDragStart={(e) => e.dataTransfer.setData("text/plain", String(t.id))}
                    onClick={() => setEditing(t)}
                    className="group cursor-grab rounded-lg border bg-card p-3 shadow-sm transition-all hover:border-primary/40 active:cursor-grabbing"
                  >
                    <div className="flex items-start gap-2">
                      <GripVertical className="mt-0.5 size-4 shrink-0 text-muted-foreground opacity-0 group-hover:opacity-100" />
                      <p className={cn("flex-1 text-sm font-medium", t.status === "done" && "text-muted-foreground line-through")}>{t.title}</p>
                    </div>
                    {t.description && <p className="ml-6 mt-1 line-clamp-2 text-xs text-muted-foreground">{t.description}</p>}
                    <div className="ml-6 mt-2 flex flex-wrap items-center gap-1.5">
                      <Badge variant={PRIORITY_VARIANT[t.priority]}>{t.priority}</Badge>
                      {t.due_date && (
                        <Badge variant={isOverdue(t) ? "destructive" : "outline"}>
                          {isOverdue(t) ? <AlertTriangle className="size-3" /> : <Calendar className="size-3" />}
                          {formatDate(t.due_date + "T00:00", { month: "short", day: "numeric" })}
                        </Badge>
                      )}
                    </div>
                    {/* Keyboard/touch-friendly move controls */}
                    <div className="ml-6 mt-2 hidden gap-1 group-hover:flex">
                      {(["todo", "in_progress", "done"] as TaskStatus[])
                        .filter((s) => s !== t.status)
                        .map((s) => (
                          <button
                            key={s}
                            onClick={(e) => {
                              e.stopPropagation();
                              moveTask(t.id, s);
                            }}
                            className="rounded border px-1.5 py-0.5 text-[10px] text-muted-foreground hover:border-primary hover:text-foreground"
                          >
                            → {s.replace("_", " ")}
                          </button>
                        ))}
                    </div>
                  </div>
                ))}
                {col.tasks.length === 0 && (
                  <p className="rounded-lg border border-dashed p-6 text-center text-xs text-muted-foreground">Drop tasks here</p>
                )}
              </div>
            </div>
          ))}
        </div>
      ) : (
        report && <ReportView report={report} />
      )}

      <Dialog open={!!editing} onOpenChange={(o) => !o && setEditing(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>{editing?.id ? "Edit task" : "New task"}</DialogTitle>
          </DialogHeader>
          {editing && (
            <div className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="t-title">Title</Label>
                <Input id="t-title" autoFocus value={editing.title ?? ""} onChange={(e) => setEditing({ ...editing, title: e.target.value })} />
              </div>
              <div className="space-y-2">
                <Label htmlFor="t-desc">Description</Label>
                <Textarea id="t-desc" value={editing.description ?? ""} onChange={(e) => setEditing({ ...editing, description: e.target.value })} />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="t-status">Status</Label>
                  <Select id="t-status" value={editing.status} onChange={(e) => setEditing({ ...editing, status: e.target.value as TaskStatus })}>
                    <option value="todo">To Do</option>
                    <option value="in_progress">In Progress</option>
                    <option value="done">Done</option>
                  </Select>
                </div>
                <div className="space-y-2">
                  <Label htmlFor="t-prio">Priority</Label>
                  <Select id="t-prio" value={editing.priority} onChange={(e) => setEditing({ ...editing, priority: e.target.value as Priority })}>
                    <option value="low">Low</option>
                    <option value="medium">Medium</option>
                    <option value="high">High</option>
                  </Select>
                </div>
                <div className="space-y-2">
                  <Label htmlFor="t-due">Due date</Label>
                  <Input id="t-due" type="date" value={editing.due_date ?? ""} onChange={(e) => setEditing({ ...editing, due_date: e.target.value || null })} />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="t-proj">Project</Label>
                  <Select
                    id="t-proj"
                    value={editing.project_id ?? ""}
                    onChange={(e) => setEditing({ ...editing, project_id: e.target.value ? Number(e.target.value) : null })}
                  >
                    <option value="">No project</option>
                    {projects?.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.name}
                      </option>
                    ))}
                  </Select>
                </div>
              </div>
            </div>
          )}
          <DialogFooter>
            {editing?.id && (
              <Button variant="ghost" className="mr-auto" onClick={() => deleteTask(editing)}>
                <Trash2 className="text-red-400" /> Delete
              </Button>
            )}
            <Button variant="ghost" onClick={() => setEditing(null)}>
              Cancel
            </Button>
            <Button variant="gradient" onClick={saveTask} loading={saving}>
              Save
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Dialog open={projectDialog} onOpenChange={setProjectDialog}>
        <DialogContent>
          <form onSubmit={createProject} className="space-y-4">
            <DialogHeader>
              <DialogTitle>New project</DialogTitle>
            </DialogHeader>
            <Input autoFocus placeholder="Project name" value={projectName} onChange={(e) => setProjectName(e.target.value)} />
            <DialogFooter>
              <Button type="submit" variant="gradient" disabled={!projectName.trim()}>
                Create project
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  );
}

function ReportView({ report }: { report: ProductivityReport }) {
  const maxWeek = Math.max(1, ...report.weekly_completed.map((w) => w.count));
  const prios: Priority[] = ["high", "medium", "low"];
  const stats = [
    { label: "Total tasks", value: report.total_tasks },
    { label: "Completed", value: report.completed_tasks },
    { label: "In progress", value: report.in_progress_tasks },
    { label: "Overdue", value: report.overdue_tasks },
  ];
  return (
    <div className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {stats.map((s) => (
          <Card key={s.label} className="p-5">
            <p className="text-sm text-muted-foreground">{s.label}</p>
            <p className="mt-2 text-3xl font-semibold">{s.value}</p>
          </Card>
        ))}
      </div>
      <div className="grid gap-4 lg:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle>Completion rate</CardTitle>
            <CardDescription>Share of all tasks marked done</CardDescription>
          </CardHeader>
          <CardContent>
            <p className="text-4xl font-semibold gradient-text">{Math.round(report.completion_rate * 100)}%</p>
            <Progress value={report.completion_rate * 100} className="mt-4" />
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>By priority</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {prios.map((p) => {
              const n = report.by_priority[p] ?? 0;
              return (
                <div key={p}>
                  <div className="mb-1 flex justify-between text-sm capitalize">
                    <span>{p}</span>
                    <span className="text-muted-foreground">{n}</span>
                  </div>
                  <Progress value={report.total_tasks ? (n / report.total_tasks) * 100 : 0} />
                </div>
              );
            })}
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Weekly completed</CardTitle>
            <CardDescription>Last 4 weeks</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="flex h-32 items-end gap-3">
              {report.weekly_completed.map((w) => (
                <div key={w.week} className="flex flex-1 flex-col items-center gap-1">
                  <span className="text-xs text-muted-foreground">{w.count}</span>
                  <div
                    className="w-full rounded-t-md bg-gradient-to-t from-emerald-600 to-teal-400"
                    style={{ height: `${(w.count / maxWeek) * 100}%`, minHeight: 4 }}
                  />
                  <span className="text-[10px] text-muted-foreground">
                    {formatDate(w.week + "T00:00", { month: "short", day: "numeric" })}
                  </span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
