"use client";
import * as React from "react";
import { useRouter } from "next/navigation";
import { api, tokenStore } from "@/lib/api";
import type { User } from "@/lib/types";
import { ToastProvider } from "@/components/ui/toast";

type Theme = "dark" | "light";

interface AuthState {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, fullName: string) => Promise<void>;
  logout: () => void;
  refresh: () => Promise<void>;
  setUser: (u: User) => void;
}

const AuthContext = React.createContext<AuthState | null>(null);
const ThemeContext = React.createContext<{ theme: Theme; setTheme: (t: Theme) => void }>({
  theme: "dark",
  setTheme: () => {},
});

function applyTheme(t: Theme) {
  document.documentElement.classList.toggle("dark", t === "dark");
  localStorage.setItem("nexus_theme", t);
}

export function Providers({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [user, setUser] = React.useState<User | null>(null);
  const [loading, setLoading] = React.useState(true);
  const [theme, setThemeState] = React.useState<Theme>("dark");

  React.useEffect(() => {
    const t = (localStorage.getItem("nexus_theme") as Theme) || "dark";
    setThemeState(t);
    applyTheme(t);
  }, []);

  const setTheme = React.useCallback((t: Theme) => {
    setThemeState(t);
    applyTheme(t);
    if (tokenStore.get()) api.patch("/auth/me", { preferences: { theme: t } }).catch(() => {});
  }, []);

  const refresh = React.useCallback(async () => {
    if (!tokenStore.get()) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      setUser(await api.get<User>("/auth/me"));
    } catch {
      tokenStore.clear();
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  React.useEffect(() => {
    refresh();
  }, [refresh]);

  const login = async (email: string, password: string) => {
    const { access_token } = await api.post<{ access_token: string }>("/auth/login", { email, password });
    tokenStore.set(access_token);
    const me = await api.get<User>("/auth/me");
    setUser(me);
    if (me.preferences?.theme) setTheme(me.preferences.theme);
  };

  const register = async (email: string, password: string, fullName: string) => {
    await api.post("/auth/register", { email, password, full_name: fullName });
    await login(email, password);
  };

  const logout = () => {
    api.post("/auth/logout").catch(() => {});
    tokenStore.clear();
    setUser(null);
    router.push("/login");
  };

  return (
    <ThemeContext.Provider value={{ theme, setTheme }}>
      <AuthContext.Provider value={{ user, loading, login, register, logout, refresh, setUser }}>
        <ToastProvider>{children}</ToastProvider>
      </AuthContext.Provider>
    </ThemeContext.Provider>
  );
}

export function useAuth() {
  const ctx = React.useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside <Providers>");
  return ctx;
}

export const useTheme = () => React.useContext(ThemeContext);
