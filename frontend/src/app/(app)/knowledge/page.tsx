"use client";
import * as React from "react";
import { BookMarked, Plus, Star, Search, Sparkles, Tag, Trash2, Folder, X, Link2 } from "lucide-react";
import { api } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import type { Category, Note } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Input, Label, Select, Textarea } from "@/components/ui/input";
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { EmptyState, PageHeader, Skeleton } from "@/components/ui/misc";
import { Markdown } from "@/components/markdown";
import { useToast } from "@/components/ui/toast";
import { cn, timeAgo } from "@/lib/utils";

interface Related {
  id: number;
  title: string;
  score: number;
}

const COLORS = ["#8b5cf6", "#3b82f6", "#10b981", "#f59e0b", "#ef4444", "#ec4899"];

export default function KnowledgePage() {
  const toast = useToast();
  const [filter, setFilter] = React.useState<{ favorite?: boolean; category_id?: number; tag?: string }>({});
  const [query, setQuery] = React.useState("");
  const [semantic, setSemantic] = React.useState(false);
  const [semanticResults, setSemanticResults] = React.useState<Related[] | null>(null);

  const qs = new URLSearchParams();
  if (filter.favorite) qs.set("favorite", "true");
  if (filter.category_id) qs.set("category_id", String(filter.category_id));
  if (filter.tag) qs.set("tag", filter.tag);
  if (query && !semantic) qs.set("query", query);
  const { data: notes, loading, reload } = useApi<Note[]>(`/knowledge/notes?${qs.toString()}`);
  const { data: categories, reload: reloadCats } = useApi<Category[]>("/knowledge/categories");
  const { data: tags, reload: reloadTags } = useApi<string[]>("/knowledge/tags");

  const [editing, setEditing] = React.useState<Partial<Note> | null>(null);
  const [tagInput, setTagInput] = React.useState("");
  const [saving, setSaving] = React.useState(false);
  const [viewing, setViewing] = React.useState<Note | null>(null);
  const [related, setRelated] = React.useState<Related[]>([]);
  const [newCat, setNewCat] = React.useState("");

  React.useEffect(() => {
    if (!semantic || !query.trim()) {
      setSemanticResults(null);
      return;
    }
    const t = setTimeout(async () => {
      try {
        setSemanticResults(await api.get<Related[]>(`/knowledge/notes/search?q=${encodeURIComponent(query)}&k=10`));
      } catch {
        setSemanticResults([]);
      }
    }, 300);
    return () => clearTimeout(t);
  }, [semantic, query]);

  const refreshAll = () => {
    reload();
    reloadTags();
  };

  async function save() {
    if (!editing?.title?.trim()) {
      toast("Title is required", "error");
      return;
    }
    setSaving(true);
    const body = {
      title: editing.title,
      body: editing.body ?? "",
      tags: editing.tags ?? [],
      category_id: editing.category_id ?? null,
      is_favorite: editing.is_favorite ?? false,
    };
    try {
      if (editing.id) await api.patch(`/knowledge/notes/${editing.id}`, body);
      else await api.post("/knowledge/notes", body);
      toast(editing.id ? "Note updated" : "Note created");
      setEditing(null);
      refreshAll();
    } catch (e) {
      toast(e instanceof Error ? e.message : "Save failed", "error");
    } finally {
      setSaving(false);
    }
  }

  async function toggleFavorite(n: Note) {
    await api.patch(`/knowledge/notes/${n.id}`, { is_favorite: !n.is_favorite });
    reload();
  }

  async function remove(n: Note) {
    if (!confirm(`Delete "${n.title}"?`)) return;
    await api.del(`/knowledge/notes/${n.id}`);
    toast("Note deleted");
    setViewing(null);
    refreshAll();
  }

  async function openNote(id: number) {
    try {
      const [n, rel] = await Promise.all([
        api.get<Note>(`/knowledge/notes/${id}`),
        api.get<Related[]>(`/knowledge/notes/${id}/related`),
      ]);
      setViewing(n);
      setRelated(rel.filter((r) => r.score > 0.05));
    } catch (e) {
      toast(e instanceof Error ? e.message : "Failed to open note", "error");
    }
  }

  async function addCategory(e: React.FormEvent) {
    e.preventDefault();
    if (!newCat.trim()) return;
    await api.post("/knowledge/categories", { name: newCat.trim(), color: COLORS[(categories?.length ?? 0) % COLORS.length] });
    setNewCat("");
    reloadCats();
  }

  async function deleteCategory(c: Category) {
    if (!confirm(`Delete category "${c.name}"? Notes are kept.`)) return;
    await api.del(`/knowledge/categories/${c.id}`);
    if (filter.category_id === c.id) setFilter({});
    reloadCats();
    reload();
  }

  function addTag() {
    const t = tagInput.trim().toLowerCase();
    if (!t || !editing) return;
    setEditing({ ...editing, tags: Array.from(new Set([...(editing.tags ?? []), t])) });
    setTagInput("");
  }

  const list: (Note | Related)[] = semanticResults ?? notes ?? [];

  return (
    <div className="p-6 lg:p-8">
      <PageHeader
        title="Knowledge Vault"
        description="Your notes, organized with categories and tags — and searchable by meaning."
        actions={
          <Button variant="gradient" onClick={() => setEditing({ tags: [] })}>
            <Plus /> New note
          </Button>
        }
      />

      <div className="grid gap-6 lg:grid-cols-[220px_1fr]">
        <aside className="space-y-6">
          <div className="space-y-1">
            <button
              onClick={() => setFilter({})}
              className={cn("flex w-full items-center gap-2 rounded-md px-3 py-2 text-sm", !filter.favorite && !filter.category_id && !filter.tag ? "bg-muted font-medium" : "hover:bg-muted/60")}
            >
              <BookMarked className="size-4" /> All notes
            </button>
            <button
              onClick={() => setFilter({ favorite: true })}
              className={cn("flex w-full items-center gap-2 rounded-md px-3 py-2 text-sm", filter.favorite ? "bg-muted font-medium" : "hover:bg-muted/60")}
            >
              <Star className="size-4 text-amber-400" /> Favorites
            </button>
          </div>
          <div>
            <p className="mb-2 px-3 text-xs font-medium uppercase tracking-wide text-muted-foreground">Categories</p>
            <div className="space-y-1">
              {categories?.map((c) => (
                <div key={c.id} className={cn("group flex items-center rounded-md", filter.category_id === c.id ? "bg-muted" : "hover:bg-muted/60")}>
                  <button className="flex flex-1 items-center gap-2 px-3 py-2 text-sm" onClick={() => setFilter({ category_id: c.id })}>
                    <Folder className="size-4" style={{ color: c.color }} /> {c.name}
                  </button>
                  <button aria-label={`Delete ${c.name}`} onClick={() => deleteCategory(c)} className="mr-2 opacity-0 group-hover:opacity-100">
                    <X className="size-3.5 text-muted-foreground hover:text-red-400" />
                  </button>
                </div>
              ))}
            </div>
            <form onSubmit={addCategory} className="mt-2 flex gap-1 px-1">
              <Input className="h-8" placeholder="New category" value={newCat} onChange={(e) => setNewCat(e.target.value)} />
              <Button size="icon" variant="outline" className="size-8 shrink-0" type="submit" aria-label="Add category">
                <Plus />
              </Button>
            </form>
          </div>
          {(tags?.length ?? 0) > 0 && (
            <div>
              <p className="mb-2 px-3 text-xs font-medium uppercase tracking-wide text-muted-foreground">Tags</p>
              <div className="flex flex-wrap gap-1.5 px-2">
                {tags!.map((t) => (
                  <button key={t} onClick={() => setFilter({ tag: t })}>
                    <Badge variant={filter.tag === t ? "default" : "secondary"}>#{t}</Badge>
                  </button>
                ))}
              </div>
            </div>
          )}
        </aside>

        <div>
          <div className="mb-4 flex flex-col gap-2 sm:flex-row">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
              <Input
                className="pl-9"
                placeholder={semantic ? "Describe what you're looking for…" : "Search titles and content…"}
                value={query}
                onChange={(e) => setQuery(e.target.value)}
              />
            </div>
            <Button variant={semantic ? "secondary" : "outline"} onClick={() => setSemantic((s) => !s)}>
              <Sparkles className={cn(semantic && "text-violet-400")} /> Semantic {semantic ? "on" : "off"}
            </Button>
          </div>

          {loading && !notes ? (
            <div className="grid gap-4 md:grid-cols-2">
              {Array.from({ length: 4 }).map((_, i) => (
                <Skeleton key={i} className="h-32" />
              ))}
            </div>
          ) : list.length === 0 ? (
            <EmptyState
              icon={BookMarked}
              title="No notes found"
              description="Capture an idea, a meeting summary or a code snippet."
              action={
                <Button variant="outline" onClick={() => setEditing({ tags: [] })}>
                  <Plus /> Create a note
                </Button>
              }
            />
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              {list.map((item) => {
                const n = "body" in item ? item : null;
                return (
                  <Card
                    key={item.id}
                    className="group cursor-pointer p-5 transition-colors hover:border-primary/40"
                    onClick={() => openNote(item.id)}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <p className="font-medium">{item.title}</p>
                      {n ? (
                        <button
                          aria-label="Toggle favorite"
                          onClick={(e) => {
                            e.stopPropagation();
                            toggleFavorite(n);
                          }}
                        >
                          <Star className={cn("size-4", n.is_favorite ? "fill-amber-400 text-amber-400" : "text-muted-foreground")} />
                        </button>
                      ) : (
                        <Badge>{Math.round((item as Related).score * 100)}% match</Badge>
                      )}
                    </div>
                    {n && (
                      <>
                        <p className="mt-2 line-clamp-3 text-sm text-muted-foreground">{n.body || "Empty note"}</p>
                        <div className="mt-3 flex flex-wrap items-center gap-1.5">
                          {n.category_name && (
                            <Badge variant="outline">
                              <Folder className="size-3" /> {n.category_name}
                            </Badge>
                          )}
                          {n.tags.map((t) => (
                            <Badge key={t} variant="secondary">
                              #{t}
                            </Badge>
                          ))}
                          <span className="ml-auto text-xs text-muted-foreground">{timeAgo(n.updated_at)}</span>
                        </div>
                      </>
                    )}
                  </Card>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {/* View dialog */}
      <Dialog open={!!viewing} onOpenChange={(o) => !o && setViewing(null)}>
        <DialogContent className="max-w-2xl">
          {viewing && (
            <>
              <DialogHeader>
                <DialogTitle>{viewing.title}</DialogTitle>
                <div className="flex flex-wrap gap-1.5">
                  {viewing.category_name && <Badge variant="outline">{viewing.category_name}</Badge>}
                  {viewing.tags.map((t) => (
                    <Badge key={t} variant="secondary">
                      #{t}
                    </Badge>
                  ))}
                </div>
              </DialogHeader>
              <div className="max-h-[45vh] overflow-y-auto rounded-lg border bg-muted/20 p-4">
                <Markdown>{viewing.body || "_Empty note_"}</Markdown>
              </div>
              {related.length > 0 && (
                <div>
                  <p className="mb-2 flex items-center gap-1 text-xs font-medium uppercase tracking-wide text-muted-foreground">
                    <Link2 className="size-3" /> Related notes
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {related.map((r) => (
                      <button key={r.id} onClick={() => openNote(r.id)}>
                        <Badge variant="default">
                          {r.title} · {Math.round(r.score * 100)}%
                        </Badge>
                      </button>
                    ))}
                  </div>
                </div>
              )}
              <DialogFooter>
                <Button variant="ghost" onClick={() => remove(viewing)}>
                  <Trash2 className="text-red-400" /> Delete
                </Button>
                <Button
                  variant="gradient"
                  onClick={() => {
                    setEditing(viewing);
                    setViewing(null);
                  }}
                >
                  Edit
                </Button>
              </DialogFooter>
            </>
          )}
        </DialogContent>
      </Dialog>

      {/* Edit dialog */}
      <Dialog open={!!editing} onOpenChange={(o) => !o && setEditing(null)}>
        <DialogContent className="max-w-2xl">
          <DialogHeader>
            <DialogTitle>{editing?.id ? "Edit note" : "New note"}</DialogTitle>
          </DialogHeader>
          {editing && (
            <div className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="title">Title</Label>
                <Input id="title" value={editing.title ?? ""} onChange={(e) => setEditing({ ...editing, title: e.target.value })} />
              </div>
              <div className="space-y-2">
                <Label htmlFor="body">Content (Markdown supported)</Label>
                <Textarea id="body" rows={8} value={editing.body ?? ""} onChange={(e) => setEditing({ ...editing, body: e.target.value })} />
              </div>
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="cat">Category</Label>
                  <Select
                    id="cat"
                    value={editing.category_id ?? ""}
                    onChange={(e) => setEditing({ ...editing, category_id: e.target.value ? Number(e.target.value) : null })}
                  >
                    <option value="">None</option>
                    {categories?.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name}
                      </option>
                    ))}
                  </Select>
                </div>
                <div className="space-y-2">
                  <Label htmlFor="tag">Tags</Label>
                  <div className="flex gap-1">
                    <Input
                      id="tag"
                      value={tagInput}
                      placeholder="Add tag + Enter"
                      onChange={(e) => setTagInput(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === "Enter") {
                          e.preventDefault();
                          addTag();
                        }
                      }}
                    />
                    <Button type="button" size="icon" variant="outline" onClick={addTag} aria-label="Add tag">
                      <Tag />
                    </Button>
                  </div>
                </div>
              </div>
              {(editing.tags?.length ?? 0) > 0 && (
                <div className="flex flex-wrap gap-1.5">
                  {editing.tags!.map((t) => (
                    <button key={t} onClick={() => setEditing({ ...editing, tags: editing.tags!.filter((x) => x !== t) })}>
                      <Badge variant="secondary">
                        #{t} <X className="size-3" />
                      </Badge>
                    </button>
                  ))}
                </div>
              )}
              <label className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={!!editing.is_favorite}
                  onChange={(e) => setEditing({ ...editing, is_favorite: e.target.checked })}
                  className="accent-violet-500"
                />
                Mark as favorite
              </label>
            </div>
          )}
          <DialogFooter>
            <Button variant="ghost" onClick={() => setEditing(null)}>
              Cancel
            </Button>
            <Button variant="gradient" onClick={save} loading={saving}>
              Save note
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
