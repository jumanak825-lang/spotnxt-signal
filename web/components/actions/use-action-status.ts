"use client";

import { useCallback, useEffect, useState } from "react";

export type ActionStatus = "open" | "accepted" | "dismissed";

const STORAGE_KEY = "spotnxt-signal:action-status";

/**
 * Accept and dismiss decisions, kept in localStorage.
 *
 * Nothing is sent anywhere: the prototype applies no changes to an ad account,
 * so a decision is a local note that survives a reload. The Impact Simulator
 * reads the same key, so accepting an action there and here stays in step.
 */
export function useActionStatus() {
  const [status, setStatusMap] = useState<Record<string, ActionStatus>>({});
  const [ready, setReady] = useState(false);

  useEffect(() => {
    try {
      const raw = window.localStorage.getItem(STORAGE_KEY);
      if (raw) setStatusMap(JSON.parse(raw) as Record<string, ActionStatus>);
    } catch {
      // A blocked or corrupt store just means we start from a clean slate.
    }
    setReady(true);
  }, []);

  const persist = useCallback((next: Record<string, ActionStatus>) => {
    setStatusMap(next);
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
      window.dispatchEvent(new CustomEvent("spotnxt-signal:status-change"));
    } catch {
      // Not being able to persist should not break the page.
    }
  }, []);

  const setStatus = useCallback(
    (id: string, value: ActionStatus) => {
      setStatusMap((current) => {
        const next = { ...current };
        if (value === "open") delete next[id];
        else next[id] = value;
        try {
          window.localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
          window.dispatchEvent(new CustomEvent("spotnxt-signal:status-change"));
        } catch {
          // ignore
        }
        return next;
      });
    },
    [],
  );

  const reset = useCallback(() => persist({}), [persist]);

  // Keep two tabs, and the simulator on another route, in step.
  useEffect(() => {
    const reload = () => {
      try {
        const raw = window.localStorage.getItem(STORAGE_KEY);
        setStatusMap(raw ? (JSON.parse(raw) as Record<string, ActionStatus>) : {});
      } catch {
        // ignore
      }
    };
    window.addEventListener("storage", reload);
    window.addEventListener("spotnxt-signal:status-change", reload);
    return () => {
      window.removeEventListener("storage", reload);
      window.removeEventListener("spotnxt-signal:status-change", reload);
    };
  }, []);

  return { status, setStatus, reset, ready };
}
