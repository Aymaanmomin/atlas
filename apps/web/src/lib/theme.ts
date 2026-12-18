export type Theme = "dark" | "light";

export const THEME_STORAGE_KEY = "atlas-theme";

/** A remembered choice wins; otherwise follow the system; with no signal at all, dark. */
export function resolveTheme(stored: string | null, systemPrefersLight: boolean): Theme {
  if (stored === "dark" || stored === "light") return stored;
  return systemPrefersLight ? "light" : "dark";
}

export function applyTheme(theme: Theme, root: HTMLElement = document.documentElement): void {
  root.classList.toggle("dark", theme === "dark");
  root.style.colorScheme = theme;
}

export function currentTheme(root: HTMLElement = document.documentElement): Theme {
  return root.classList.contains("dark") ? "dark" : "light";
}

export function readStoredTheme(): string | null {
  try {
    return localStorage.getItem(THEME_STORAGE_KEY);
  } catch {
    return null; // storage blocked (privacy mode): fall back to the system setting
  }
}

export function storeTheme(theme: Theme): void {
  try {
    localStorage.setItem(THEME_STORAGE_KEY, theme);
  } catch {
    // not persisted; the toggle still works for this page view
  }
}

/** Subscribe to theme changes (class flips on <html>), for useSyncExternalStore. */
export function subscribeTheme(onChange: () => void): () => void {
  const observer = new MutationObserver(onChange);
  observer.observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
  return () => observer.disconnect();
}

/**
 * Runs inline in <head> before first paint, so the page never flashes the wrong theme.
 * Mirrors resolveTheme + applyTheme; kept tiny and dependency-free.
 */
export const THEME_INIT_SCRIPT = `(function(){try{var s=localStorage.getItem(${JSON.stringify(
  THEME_STORAGE_KEY,
)});var t=s==="light"||s==="dark"?s:(matchMedia("(prefers-color-scheme: light)").matches?"light":"dark");var r=document.documentElement;r.classList.toggle("dark",t==="dark");r.style.colorScheme=t}catch(e){}})()`;
