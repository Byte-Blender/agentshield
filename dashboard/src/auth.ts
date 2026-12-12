import { useSyncExternalStore } from "react";

const STORAGE_KEY = "agentshield_api_key";
const listeners = new Set<() => void>();

export function getApiKey(): string {
  return localStorage.getItem(STORAGE_KEY) ?? "";
}

export function setApiKey(key: string): void {
  if (key) localStorage.setItem(STORAGE_KEY, key);
  else localStorage.removeItem(STORAGE_KEY);
  listeners.forEach((listener) => listener());
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

/** Reactive API key: updates every component when the key is set or cleared. */
export function useApiKey(): string {
  return useSyncExternalStore(subscribe, getApiKey, () => "");
}
