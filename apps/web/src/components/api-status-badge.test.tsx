import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ApiStatusBadge } from "@/components/api-status-badge";

describe("ApiStatusBadge", () => {
  it("shows ok", () => {
    render(<ApiStatusBadge health={{ state: "ok", version: "0.1.0" }} />);
    expect(screen.getByText("API: ok")).toBeInTheDocument();
  });

  it("shows unreachable with the reason as a tooltip", () => {
    render(<ApiStatusBadge health={{ state: "unreachable", reason: "HTTP 500" }} />);
    expect(screen.getByText("API: unreachable")).toHaveAttribute("title", "HTTP 500");
  });
});
