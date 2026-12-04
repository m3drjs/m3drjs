"use client";
import * as React from "react";
import Link from "next/link";
import { FileText, UploadCloud, Trash2, Loader2, AlertCircle, CheckCircle2, Search } from "lucide-react";
import { api } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import type { DocumentItem } from "@/lib/types";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { EmptyState, PageHeader, Skeleton } from "@/components/ui/misc";
import { useToast } from "@/components/ui/toast";
import { cn, formatBytes, timeAgo } from "@/lib/utils";

const ACCEPT = ".pdf,.txt,.md,.csv,.json";

export default function DocumentsPage() {
  const toast = useToast();
  const { data: docs, loading, reload } = useApi<DocumentItem[]>("/documents?page_size=100");
  const [uploading, setUploading] = React.useState<string[]>([]);
  const [drag, setDrag] = React.useState(false);
  const [query, setQuery] = React.useState("");
  const fileRef = React.useRef<HTMLInputElement>(null);

  async function upload(files: FileList | File[]) {
    for (const file of Array.from(files)) {
      setUploading((u) => [...u, file.name]);
      try {
        const fd = new FormData();
        fd.append("file", file);
        const doc = await api.post<DocumentItem>("/documents", fd);
        if (doc.status === "failed") toast(`${file.name}: ${doc.error ?? "processing failed"}`, "error");
        else toast(`${file.name} processed — ${doc.summary.chunk_count ?? 0} chunks indexed`);
      } catch (e) {
        toast(`${file.name}: ${e instanceof Error ? e.message : "upload failed"}`, "error");
      } finally {
        setUploading((u) => u.filter((n) => n !== file.name));
        reload();
      }
    }
  }

  async function remove(id: number, name: string) {
    if (!confirm(`Delete "${name}"? This removes its chunks and summary.`)) return;
    try {
      await api.del(`/documents/${id}`);
      toast("Document deleted");
      reload();
    } catch (e) {
      toast(e instanceof Error ? e.message : "Delete failed", "error");
    }
  }

  const filtered = (docs ?? []).filter((d) => d.original_name.toLowerCase().includes(query.toLowerCase()));

  return (
    <div className="p-6 lg:p-8">
      <PageHeader
        title="Document Intelligence"
        description="Upload PDFs or text files. NEXUS extracts, chunks, embeds and summarizes them so you can ask questions with citations."
        actions={
          <Button variant="gradient" onClick={() => fileRef.current?.click()}>
            <UploadCloud /> Upload
          </Button>
        }
      />
      <input
        ref={fileRef}
        type="file"
        accept={ACCEPT}
        multiple
        hidden
        onChange={(e) => {
          if (e.target.files?.length) upload(e.target.files);
          e.target.value = "";
        }}
      />

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDrag(true);
        }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDrag(false);
          if (e.dataTransfer.files.length) upload(e.dataTransfer.files);
        }}
        onClick={() => fileRef.current?.click()}
        className={cn(
          "mb-6 flex cursor-pointer flex-col items-center justify-center gap-2 rounded-xl border-2 border-dashed p-8 text-center transition-colors",
          drag ? "border-primary bg-primary/10" : "hover:border-primary/50 hover:bg-muted/40",
        )}
      >
        <UploadCloud className="size-8 text-primary" />
        <p className="font-medium">Drop files here or click to browse</p>
        <p className="text-xs text-muted-foreground">PDF, TXT, MD, CSV, JSON · up to 25 MB</p>
      </div>

      {uploading.length > 0 && (
        <div className="mb-4 space-y-2">
          {uploading.map((n) => (
            <div key={n} className="flex items-center gap-2 rounded-lg border bg-card px-4 py-3 text-sm">
              <Loader2 className="size-4 animate-spin text-primary" /> Processing <b>{n}</b> — extracting, chunking &amp;
              embedding…
            </div>
          ))}
        </div>
      )}

      {(docs?.length ?? 0) > 0 && (
        <div className="relative mb-4 max-w-sm">
          <Search className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
          <Input className="pl-9" placeholder="Filter documents…" value={query} onChange={(e) => setQuery(e.target.value)} />
        </div>
      )}

      {loading && !docs ? (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {Array.from({ length: 3 }).map((_, i) => (
            <Skeleton key={i} className="h-36" />
          ))}
        </div>
      ) : filtered.length === 0 ? (
        <EmptyState
          icon={FileText}
          title={docs?.length ? "No matching documents" : "No documents yet"}
          description={docs?.length ? "Try a different filter." : "Upload your first document to get AI summaries and Q&A."}
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {filtered.map((d) => (
            <Card key={d.id} className="group flex flex-col p-5 transition-colors hover:border-primary/40">
              <div className="flex items-start gap-3">
                <div className="grid size-10 shrink-0 place-items-center rounded-lg bg-sky-500/15 text-sky-400">
                  <FileText className="size-5" />
                </div>
                <div className="min-w-0 flex-1">
                  <Link href={`/documents/${d.id}`} className="block truncate font-medium hover:underline">
                    {d.original_name}
                  </Link>
                  <p className="text-xs text-muted-foreground">
                    {formatBytes(d.size)} · {d.page_count} page{d.page_count === 1 ? "" : "s"} · {timeAgo(d.created_at)}
                  </p>
                </div>
                <button
                  aria-label="Delete document"
                  onClick={() => remove(d.id, d.original_name)}
                  className="rounded p-1 text-muted-foreground opacity-0 hover:text-red-400 group-hover:opacity-100"
                >
                  <Trash2 className="size-4" />
                </button>
              </div>
              <p className="mt-3 line-clamp-3 flex-1 text-sm text-muted-foreground">
                {d.status === "failed" ? d.error : d.summary.summary || "No summary available."}
              </p>
              <div className="mt-4 flex items-center justify-between">
                {d.status === "ready" ? (
                  <Badge variant="success">
                    <CheckCircle2 className="size-3" /> Ready
                  </Badge>
                ) : d.status === "failed" ? (
                  <Badge variant="destructive">
                    <AlertCircle className="size-3" /> Failed
                  </Badge>
                ) : (
                  <Badge variant="warning">Processing</Badge>
                )}
                {d.status === "ready" && (
                  <Button asChild size="sm" variant="ghost">
                    <Link href={`/documents/${d.id}`}>Open &amp; ask →</Link>
                  </Button>
                )}
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
