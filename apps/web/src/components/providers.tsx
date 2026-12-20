"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createContext, type ReactNode, useContext, useEffect, useState } from "react";

type Theme = "dark" | "light";

interface ThemeContextValue {
  theme: Theme;
  toggleTheme: () => void;
  setTheme: (t: Theme) => void;
}

const ThemeContext = createContext<ThemeContextValue>({
  theme: "dark",
  toggleTheme: () => {},
  setTheme: () => {},
});

export function useKivoTheme() {
  return useContext(ThemeContext);
}

interface WorkspaceContextValue {
  activeWorkspaceId: string | null;
  setActiveWorkspaceId: (id: string | null) => void;
}

const WorkspaceContext = createContext<WorkspaceContextValue>({
  activeWorkspaceId: null,
  setActiveWorkspaceId: () => {},
});

export function useActiveWorkspace() {
  return useContext(WorkspaceContext);
}

export function Providers({ children }: { children: ReactNode }) {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            staleTime: 20_000,
            retry: 1,
            refetchOnWindowFocus: false,
          },
        },
      })
  );

  const [theme, setThemeState] = useState<Theme>("dark");
  const [activeWorkspaceId, setActiveWorkspaceIdState] = useState<string | null>(null);

  useEffect(() => {
    const savedTheme = window.localStorage.getItem("kivo-theme");
    if (savedTheme === "light" || savedTheme === "dark") {
      setThemeState(savedTheme);
      document.documentElement.setAttribute("data-theme", savedTheme);
    } else {
      document.documentElement.setAttribute("data-theme", "dark");
    }
    const savedWs = window.localStorage.getItem("kivo-active-workspace");
    if (savedWs) setActiveWorkspaceIdState(savedWs);
  }, []);

  const setTheme = (next: Theme) => {
    setThemeState(next);
    window.localStorage.setItem("kivo-theme", next);
    document.documentElement.setAttribute("data-theme", next);
  };

  const toggleTheme = () => setTheme(theme === "dark" ? "light" : "dark");

  const setActiveWorkspaceId = (id: string | null) => {
    setActiveWorkspaceIdState(id);
    if (id) window.localStorage.setItem("kivo-active-workspace", id);
    else window.localStorage.removeItem("kivo-active-workspace");
  };

  return (
    <ThemeContext.Provider value={{ theme, toggleTheme, setTheme }}>
      <WorkspaceContext.Provider value={{ activeWorkspaceId, setActiveWorkspaceId }}>
        <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
      </WorkspaceContext.Provider>
    </ThemeContext.Provider>
  );
}
