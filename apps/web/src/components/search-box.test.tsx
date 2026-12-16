import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { SearchBox } from "@/components/search-box";

const push = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ push }) }));

const RESULTS = [
  { ticker: "NVDA", cik: 1045810, name: "Nvidia", sector: "Information Technology" },
  { ticker: "NVR", cik: 906163, name: "NVR, Inc.", sector: "Consumer Discretionary" },
];

beforeEach(() => {
  push.mockReset();
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue(new Response(JSON.stringify(RESULTS), { status: 200 })),
  );
});
afterEach(() => vi.unstubAllGlobals());

async function typeQuery(text: string) {
  const user = userEvent.setup();
  const input = screen.getByRole("combobox", { name: /search s&p 500 companies/i });
  await user.type(input, text);
  await screen.findByRole("listbox");
  return { user, input };
}

describe("SearchBox", () => {
  it("queries the same-origin search route and lists results", async () => {
    render(<SearchBox />);
    await typeQuery("nv");
    expect(screen.getAllByRole("option")).toHaveLength(2);
    expect(vi.mocked(fetch).mock.calls.at(-1)?.[0]).toBe("/api/search?q=nv");
  });

  it("moves with arrow keys (wrapping) and opens the active result on Enter", async () => {
    render(<SearchBox />);
    const { user, input } = await typeQuery("nv");
    const options = () => screen.getAllByRole("option");
    expect(options()[0]).toHaveAttribute("aria-selected", "true");
    await user.keyboard("{ArrowDown}");
    expect(options()[1]).toHaveAttribute("aria-selected", "true");
    expect(input).toHaveAttribute("aria-activedescendant", options()[1].id);
    await user.keyboard("{ArrowDown}"); // wraps to the top
    expect(options()[0]).toHaveAttribute("aria-selected", "true");
    await user.keyboard("{ArrowUp}{Enter}"); // wraps to the bottom
    expect(push).toHaveBeenCalledWith("/company/NVR");
  });

  it("closes on Escape", async () => {
    render(<SearchBox />);
    const { user, input } = await typeQuery("nv");
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
    expect(input).toHaveAttribute("aria-expanded", "false");
  });

  it("clearing the query hides results", async () => {
    render(<SearchBox />);
    const { user, input } = await typeQuery("nv");
    await user.clear(input);
    await waitFor(() => expect(screen.queryByRole("listbox")).not.toBeInTheDocument());
  });
});
