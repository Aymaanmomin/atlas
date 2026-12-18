import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it } from "vitest";

import { ThemeToggle } from "@/components/theme-toggle";
import { applyTheme, THEME_STORAGE_KEY } from "@/lib/theme";

afterEach(() => {
  localStorage.clear();
  applyTheme("dark");
});

describe("ThemeToggle", () => {
  it("flips the theme and remembers the choice", async () => {
    applyTheme("dark");
    render(<ThemeToggle />);
    const user = userEvent.setup();

    await user.click(screen.getByRole("button", { name: "Switch to light theme" }));
    expect(document.documentElement.classList.contains("dark")).toBe(false);
    expect(localStorage.getItem(THEME_STORAGE_KEY)).toBe("light");

    await user.click(await screen.findByRole("button", { name: "Switch to dark theme" }));
    expect(document.documentElement.classList.contains("dark")).toBe(true);
    expect(localStorage.getItem(THEME_STORAGE_KEY)).toBe("dark");
  });
});
