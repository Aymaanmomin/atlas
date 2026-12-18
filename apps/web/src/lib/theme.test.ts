import { afterEach, describe, expect, it } from "vitest";

import { THEME_INIT_SCRIPT, applyTheme, currentTheme, resolveTheme } from "@/lib/theme";

describe("resolveTheme", () => {
  it("prefers a remembered choice over the system setting", () => {
    expect(resolveTheme("dark", true)).toBe("dark");
    expect(resolveTheme("light", false)).toBe("light");
  });

  it("follows the system setting when nothing is remembered", () => {
    expect(resolveTheme(null, true)).toBe("light");
    expect(resolveTheme(null, false)).toBe("dark");
  });

  it("ignores junk in storage", () => {
    expect(resolveTheme("purple", false)).toBe("dark");
  });
});

describe("theme on <html>", () => {
  afterEach(() => {
    localStorage.clear();
    applyTheme("dark");
  });

  it("applyTheme sets the class and color-scheme", () => {
    applyTheme("light");
    expect(currentTheme()).toBe("light");
    expect(document.documentElement.style.colorScheme).toBe("light");
    applyTheme("dark");
    expect(document.documentElement.classList.contains("dark")).toBe(true);
  });

  it("the inline head script applies a remembered choice", () => {
    applyTheme("dark");
    localStorage.setItem("atlas-theme", "light");
    new Function(THEME_INIT_SCRIPT)();
    expect(currentTheme()).toBe("light");
  });
});
