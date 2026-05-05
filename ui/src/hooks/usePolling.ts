import { useEffect, useRef } from "react";

export interface UsePollingOptions {
  intervalMs: number;
}

/**
 * Calls `fetchFn` immediately on mount, then every `intervalMs` milliseconds.
 * Clears the interval on unmount.
 */
export function usePolling(
  fetchFn: () => void | Promise<void>,
  intervalMs: number
): void {
  const fetchFnRef = useRef(fetchFn);

  useEffect(() => {
    fetchFnRef.current = fetchFn;
  }, [fetchFn]);

  useEffect(() => {
    fetchFnRef.current();

    const id = setInterval(() => {
      fetchFnRef.current();
    }, intervalMs);

    return () => clearInterval(id);
  }, [intervalMs]);
}
