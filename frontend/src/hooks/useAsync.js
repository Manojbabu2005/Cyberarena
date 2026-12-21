/**
 * FILE: src/hooks/useAsync.js
 *
 * PURPOSE:
 *   Small hook for "load data from the API when this page opens":
 *     const { data, error, loading, reload } = useAsync(() => catalog.course(slug), [slug]);
 *   It ignores results from an outdated request (e.g. the user navigated to
 *   another course before the first one loaded), avoiding flicker and
 *   "state update on unmounted component" bugs.
 */
import { useCallback, useEffect, useRef, useState } from "react";

export function useAsync(loader, deps = []) {
  const [state, setState] = useState({ data: null, error: null, loading: true });
  const requestId = useRef(0);

  // eslint-disable-next-line react-hooks/exhaustive-deps
  const run = useCallback(loader, deps);

  const reload = useCallback(async () => {
    const id = ++requestId.current;
    setState((s) => ({ ...s, loading: true, error: null }));
    try {
      const data = await run();
      if (id === requestId.current) setState({ data, error: null, loading: false });
    } catch (error) {
      if (id === requestId.current) setState({ data: null, error, loading: false });
    }
  }, [run]);

  useEffect(() => {
    reload();
  }, [reload]);

  return { ...state, reload, setData: (data) => setState((s) => ({ ...s, data })) };
}
