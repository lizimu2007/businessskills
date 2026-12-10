import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { api, errorMessage } from "../api/client";
import type { Health, Settings } from "../types";

interface MetaContextValue {
  health: Health | null;
  settings: Settings | null;
  loading: boolean;
  error: string;
  refresh: () => Promise<void>;
}

const MetaContext = createContext<MetaContextValue>({
  health: null,
  settings: null,
  loading: true,
  error: "",
  refresh: async () => undefined,
});

export function MetaProvider({ children }: { children: ReactNode }) {
  const [health, setHealth] = useState<Health | null>(null);
  const [settings, setSettings] = useState<Settings | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    try {
      const [nextHealth, nextSettings] = await Promise.all([api.health(), api.settings()]);
      setHealth(nextHealth);
      setSettings(nextSettings);
      setError("");
    } catch (exception) {
      setError(errorMessage(exception));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const value = useMemo(
    () => ({ health, settings, loading, error, refresh }),
    [health, settings, loading, error, refresh],
  );

  return <MetaContext.Provider value={value}>{children}</MetaContext.Provider>;
}

export function useMeta() {
  return useContext(MetaContext);
}
