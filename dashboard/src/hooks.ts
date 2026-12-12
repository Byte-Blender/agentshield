import { useCallback, useEffect, useState } from "react";

interface ApiState<T> {
  data: T | null;
  error: string | null;
  loading: boolean;
}

export function useApi<T>(loader: () => Promise<T>, key = "") {
  const [nonce, setNonce] = useState(0);
  const [state, setState] = useState<ApiState<T>>({
    data: null,
    error: null,
    loading: true,
  });

  useEffect(() => {
    let cancelled = false;
    setState((previous) => ({ ...previous, loading: true }));
    loader()
      .then((data) => {
        if (!cancelled) setState({ data, error: null, loading: false });
      })
      .catch((error: unknown) => {
        if (!cancelled) {
          setState((previous) => ({
            ...previous,
            error: error instanceof Error ? error.message : String(error),
            loading: false,
          }));
        }
      });
    return () => {
      cancelled = true;
    };
    // `loader` is intentionally not a dependency: callers pass inline functions.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, nonce]);

  const reload = useCallback(() => setNonce((value) => value + 1), []);
  return { ...state, reload };
}

export function usePolling(enabled: boolean, callback: () => void, intervalMs = 1500) {
  useEffect(() => {
    if (!enabled) return;
    const timer = setInterval(callback, intervalMs);
    return () => clearInterval(timer);
  }, [enabled, callback, intervalMs]);
}
