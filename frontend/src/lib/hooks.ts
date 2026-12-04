"use client";
import * as React from "react";
import { api } from "@/lib/api";

/** Minimal data-fetching hook with loading/error state and manual reload. */
export function useApi<T>(path: string | null) {
  const [data, setData] = React.useState<T | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const [loading, setLoading] = React.useState<boolean>(!!path);

  const load = React.useCallback(async () => {
    if (!path) return;
    setLoading(true);
    try {
      setData(await api.get<T>(path));
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load");
    } finally {
      setLoading(false);
    }
  }, [path]);

  React.useEffect(() => {
    load();
  }, [load]);

  return { data, setData, error, loading, reload: load };
}
