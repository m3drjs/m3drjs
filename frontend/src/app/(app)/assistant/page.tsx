"use client";
import * as React from "react";
import Link from "next/link";
import {
  Plus,
  Send,
  Square,
  Trash2,
  Pencil,
  Copy,
  Check,
  MessageSquare,
  Sparkles,
  FileText,
  Brain,
  PanelLeft,
} from "lucide-react";
import { api, streamSSE } from "@/lib/api";
import type { ChatMessage, Citation, Conversation } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { Input, Textarea } from "@/components/ui/input";
import { Markdown } from "@/components/markdown";
import { useToast } from "@/components/ui/toast";
import { useAuth } from "@/components/providers";
import { cn, timeAgo } from "@/lib/utils";

type UiMessage = Pick<ChatMessage, "role" | "content"> & { id: number | string; citations?: Citation[] };

const SUGGESTIONS = [
  "Summarize the key ideas from my documents",
  "Help me plan my week",
  "Explain retrieval-augmented generation simply",
  "Write a study plan for learning Python",
];

export default function AssistantPage() {
  const toast = useToast();
  const { user } = useAuth();
  const [conversations, setConversations] = React.useState<Conversation[]>([]);
  const [activeId, setActiveId] = React.useState<number | null>(null);
  const [messages, setMessages] = React.useState<UiMessage[]>([]);
  const [input, setInput] = React.useState("");
  const [streaming, setStreaming] = React.useState(false);
  const [useDocs, setUseDocs] = React.useState(false);
  const [useMemory, setUseMemory] = React.useState(user?.preferences?.enable_memory !== false);
  const [editingId, setEditingId] = React.useState<number | null>(null);
  const [editTitle, setEditTitle] = React.useState("");
  const [copied, setCopied] = React.useState<string | number | null>(null);
  const [showList, setShowList] = React.useState(true);
  const abortRef = React.useRef<AbortController | null>(null);
  const bottomRef = React.useRef<HTMLDivElement>(null);

  const loadConversations = React.useCallback(async () => {
    try {
      setConversations(await api.get<Conversation[]>("/conversations?page_size=100"));
    } catch (e) {
      toast(e instanceof Error ? e.message : "Failed to load conversations", "error");
    }
  }, [toast]);

  React.useEffect(() => {
    loadConversations();
  }, [loadConversations]);

  React.useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function openConversation(id: number) {
    if (streaming) return;
    setActiveId(id);
    try {
      const conv = await api.get<Conversation>(`/conversations/${id}`);
      setMessages(
        (conv.messages ?? []).map((m) => ({ id: m.id, role: m.role, content: m.content, citations: m.meta?.citations })),
      );
    } catch (e) {
      toast(e instanceof Error ? e.message : "Failed to open", "error");
    }
  }

  function newChat() {
    if (streaming) return;
    setActiveId(null);
    setMessages([]);
    setInput("");
  }

  async function send(text?: string) {
    const content = (text ?? input).trim();
    if (!content || streaming) return;
    setInput("");
    let convId = activeId;
    try {
      if (!convId) {
        const conv = await api.post<Conversation>("/conversations", {});
        convId = conv.id;
        setActiveId(conv.id);
      }
    } catch (e) {
      toast(e instanceof Error ? e.message : "Could not start conversation", "error");
      return;
    }

    const assistantKey = `a-${Date.now()}`;
    setMessages((m) => [
      ...m,
      { id: `u-${Date.now()}`, role: "user", content },
      { id: assistantKey, role: "assistant", content: "" },
    ]);
    setStreaming(true);
    const controller = new AbortController();
    abortRef.current = controller;
    try {
      await streamSSE(
        `/conversations/${convId}/messages/stream`,
        { message: content, use_documents: useDocs, use_memory: useMemory },
        (ev) => {
          if (ev.type === "token") {
            setMessages((m) => m.map((x) => (x.id === assistantKey ? { ...x, content: x.content + ev.content } : x)));
          } else if (ev.type === "citations") {
            setMessages((m) => m.map((x) => (x.id === assistantKey ? { ...x, citations: ev.citations } : x)));
          } else if (ev.type === "error") {
            setMessages((m) =>
              m.map((x) =>
                x.id === assistantKey
                  ? { ...x, content: `${x.content}${x.content ? "\n\n" : ""}> ⚠️ ${ev.message}` }
                  : x,
              ),
            );
            toast(ev.message, "error");
          }
        },
        controller.signal,
      );
    } catch (e) {
      if ((e as Error).name !== "AbortError") {
        toast(e instanceof Error ? e.message : "Streaming failed", "error");
      }
    } finally {
      setStreaming(false);
      abortRef.current = null;
      loadConversations();
    }
  }

  function stop() {
    abortRef.current?.abort();
  }

  async function rename(id: number) {
    const title = editTitle.trim();
    setEditingId(null);
    if (!title) return;
    try {
      await api.patch(`/conversations/${id}`, { title });
      loadConversations();
    } catch (e) {
      toast(e instanceof Error ? e.message : "Rename failed", "error");
    }
  }

  async function remove(id: number) {
    if (!confirm("Delete this conversation?")) return;
    try {
      await api.del(`/conversations/${id}`);
      if (activeId === id) newChat();
      loadConversations();
      toast("Conversation deleted");
    } catch (e) {
      toast(e instanceof Error ? e.message : "Delete failed", "error");
    }
  }

  async function copy(id: string | number, text: string) {
    await navigator.clipboard.writeText(text);
    setCopied(id);
    setTimeout(() => setCopied(null), 1500);
  }

  return (
    <div className="flex h-full">
      {/* Conversation list */}
      <aside className={cn("w-72 shrink-0 flex-col border-r bg-card/40", showList ? "hidden md:flex" : "hidden")}>
        <div className="p-3">
          <Button className="w-full" variant="gradient" onClick={newChat}>
            <Plus /> New chat
          </Button>
        </div>
        <div className="scrollbar-thin flex-1 space-y-1 overflow-y-auto px-2 pb-3">
          {conversations.length === 0 && (
            <p className="px-3 py-6 text-center text-sm text-muted-foreground">No conversations yet.</p>
          )}
          {conversations.map((c) => (
            <div
              key={c.id}
              className={cn(
                "group flex items-center gap-2 rounded-lg px-3 py-2 text-sm",
                activeId === c.id ? "bg-muted" : "hover:bg-muted/60",
              )}
            >
              {editingId === c.id ? (
                <Input
                  autoFocus
                  className="h-7"
                  value={editTitle}
                  onChange={(e) => setEditTitle(e.target.value)}
                  onBlur={() => rename(c.id)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") rename(c.id);
                    if (e.key === "Escape") setEditingId(null);
                  }}
                />
              ) : (
                <button className="min-w-0 flex-1 text-left" onClick={() => openConversation(c.id)}>
                  <p className="truncate font-medium">{c.title}</p>
                  <p className="text-xs text-muted-foreground">
                    {c.message_count} msgs · {timeAgo(c.updated_at)}
                  </p>
                </button>
              )}
              <div className="flex opacity-0 transition-opacity group-hover:opacity-100">
                <button
                  aria-label="Rename"
                  className="rounded p-1 hover:bg-background"
                  onClick={() => {
                    setEditingId(c.id);
                    setEditTitle(c.title);
                  }}
                >
                  <Pencil className="size-3.5" />
                </button>
                <button aria-label="Delete" className="rounded p-1 text-red-400 hover:bg-background" onClick={() => remove(c.id)}>
                  <Trash2 className="size-3.5" />
                </button>
              </div>
            </div>
          ))}
        </div>
      </aside>

      {/* Chat area */}
      <section className="flex min-w-0 flex-1 flex-col">
        <div className="flex h-14 items-center gap-2 border-b px-4">
          <Button variant="ghost" size="icon" className="hidden md:inline-flex" onClick={() => setShowList((s) => !s)} aria-label="Toggle conversations">
            <PanelLeft />
          </Button>
          <Button variant="ghost" size="sm" className="md:hidden" onClick={newChat}>
            <Plus /> New
          </Button>
          <p className="truncate font-medium">
            {conversations.find((c) => c.id === activeId)?.title ?? "New conversation"}
          </p>
          <div className="ml-auto flex items-center gap-1">
            <Button
              size="sm"
              variant={useMemory ? "secondary" : "ghost"}
              onClick={() => setUseMemory((v) => !v)}
              title="Use previous messages as context"
            >
              <Brain className={cn(useMemory && "text-violet-400")} /> Memory {useMemory ? "on" : "off"}
            </Button>
            <Button
              size="sm"
              variant={useDocs ? "secondary" : "ghost"}
              onClick={() => setUseDocs((v) => !v)}
              title="Ground answers in your uploaded documents"
            >
              <FileText className={cn(useDocs && "text-sky-400")} /> Docs {useDocs ? "on" : "off"}
            </Button>
          </div>
        </div>

        <div className="scrollbar-thin flex-1 overflow-y-auto">
          {messages.length === 0 ? (
            <div className="mx-auto flex h-full max-w-2xl flex-col items-center justify-center gap-6 p-6 text-center">
              <div className="grid size-14 place-items-center rounded-2xl bg-gradient-to-br from-violet-600 to-sky-500 shadow-xl shadow-violet-500/30">
                <Sparkles className="size-7 text-white" />
              </div>
              <div>
                <h2 className="text-2xl font-semibold">How can I help you today?</h2>
                <p className="mt-1 text-sm text-muted-foreground">
                  Turn on <b>Docs</b> to answer using your uploaded documents.
                </p>
              </div>
              <div className="grid w-full gap-2 sm:grid-cols-2">
                {SUGGESTIONS.map((s) => (
                  <button
                    key={s}
                    onClick={() => send(s)}
                    className="rounded-xl border bg-card p-3 text-left text-sm transition-colors hover:border-primary/50 hover:bg-muted"
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="mx-auto max-w-3xl space-y-6 p-4 sm:p-6">
              {messages.map((m, i) => (
                <div key={m.id} className={cn("flex gap-3 animate-fade-in", m.role === "user" && "justify-end")}>
                  {m.role === "assistant" && (
                    <div className="grid size-8 shrink-0 place-items-center rounded-lg bg-gradient-to-br from-violet-600 to-sky-500">
                      <Sparkles className="size-4 text-white" />
                    </div>
                  )}
                  <div className={cn("group max-w-[85%]", m.role === "user" && "order-first")}>
                    <div
                      className={cn(
                        "rounded-2xl px-4 py-3",
                        m.role === "user"
                          ? "bg-gradient-to-br from-violet-600 to-indigo-600 text-white"
                          : "border bg-card",
                      )}
                    >
                      {m.role === "assistant" ? (
                        m.content ? (
                          <Markdown>{m.content}</Markdown>
                        ) : (
                          <span className="inline-block h-4 w-2 animate-blink bg-foreground/70" />
                        )
                      ) : (
                        <p className="whitespace-pre-wrap text-sm">{m.content}</p>
                      )}
                      {streaming && i === messages.length - 1 && m.content && (
                        <span className="ml-0.5 inline-block h-4 w-1.5 animate-blink bg-foreground/70 align-middle" />
                      )}
                    </div>
                    {m.citations && m.citations.length > 0 && (
                      <div className="mt-2 flex flex-wrap gap-2">
                        {m.citations.map((c, ci) => (
                          <Link
                            key={c.chunk_id}
                            href={c.document_id ? `/documents/${c.document_id}` : "/documents"}
                            title={c.snippet}
                            className="inline-flex items-center gap-1 rounded-full border bg-muted/50 px-2.5 py-1 text-xs hover:border-primary/50"
                          >
                            <FileText className="size-3 text-sky-400" />[{ci + 1}] {c.document ?? "Document"}
                            {c.page ? ` · p.${c.page}` : ""}
                          </Link>
                        ))}
                      </div>
                    )}
                    {m.role === "assistant" && m.content && (
                      <button
                        onClick={() => copy(m.id, m.content)}
                        className="mt-1 inline-flex items-center gap-1 text-xs text-muted-foreground opacity-0 transition-opacity hover:text-foreground group-hover:opacity-100"
                      >
                        {copied === m.id ? <Check className="size-3" /> : <Copy className="size-3" />}
                        {copied === m.id ? "Copied" : "Copy"}
                      </button>
                    )}
                  </div>
                </div>
              ))}
              <div ref={bottomRef} />
            </div>
          )}
        </div>

        <div className="border-t p-4">
          <form
            className="mx-auto flex max-w-3xl items-end gap-2 rounded-2xl border bg-card p-2 shadow-lg focus-within:ring-2 focus-within:ring-ring"
            onSubmit={(e) => {
              e.preventDefault();
              send();
            }}
          >
            <MessageSquare className="mb-2.5 ml-2 size-4 shrink-0 text-muted-foreground" />
            <Textarea
              rows={1}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  send();
                }
              }}
              placeholder="Message NEXUS AI…  (Shift+Enter for newline)"
              className="max-h-40 min-h-[40px] resize-none border-0 bg-transparent focus-visible:ring-0"
            />
            {streaming ? (
              <Button type="button" size="icon" variant="secondary" onClick={stop} aria-label="Stop generating">
                <Square />
              </Button>
            ) : (
              <Button type="submit" size="icon" variant="gradient" disabled={!input.trim()} aria-label="Send">
                <Send />
              </Button>
            )}
          </form>
        </div>
      </section>
    </div>
  );
}
