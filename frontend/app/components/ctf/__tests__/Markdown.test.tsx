import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { Markdown } from "~/components/ctf/Markdown";

describe("Markdown notes rendering", () => {
  it("renders checklist state and secure remote images", () => {
    render(
      <Markdown text={"- [ ] Read the graph\n- [x] Mark visited\n\n![Graph](https://example.com/graph.png)"} />,
    );

    const checkboxes = screen.getAllByRole("checkbox");
    expect(checkboxes).toHaveLength(2);
    expect(checkboxes[0]).not.toBeChecked();
    expect(checkboxes[1]).toBeChecked();
    expect(screen.getByRole("img", { name: "Graph" })).toHaveAttribute("src", "https://example.com/graph.png");
  });
});
