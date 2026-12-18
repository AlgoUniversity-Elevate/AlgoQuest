import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { MarkdownManager } from "@tiptap/markdown";
import { MarkdownNoteEditor } from "~/components/MarkdownNoteEditor";
import { noteEditorExtensions } from "~/lib/noteEditorExtensions";

describe("MarkdownNoteEditor", () => {
  it("loads Markdown into rich-text headings, task lists, and images", () => {
    render(
      <MarkdownNoteEditor
        value={"## Graphs\n\n- [ ] Review traversal\n- [x] Mark visited\n\n![Diagram](https://example.com/graph.png)"}
        onChange={vi.fn()}
      />,
    );

    expect(screen.getByRole("heading", { name: "Graphs" })).toBeInTheDocument();
    expect(screen.getAllByRole("checkbox")).toHaveLength(2);
    expect(screen.getByRole("img", { name: "Diagram" })).toHaveAttribute("src", "https://example.com/graph.png");
  });

  it("round-trips rich-text structures through Markdown persistence", () => {
    const markdown = "## Graphs\n\n- [ ] Review traversal\n- [x] Mark visited\n\n```ts\nconst visited = true;\n```\n\n![Diagram](https://example.com/graph.png)";
    const manager = new MarkdownManager({ extensions: noteEditorExtensions });
    const serialized = manager.serialize(manager.parse(markdown));

    expect(serialized).toContain("## Graphs");
    expect(serialized).toContain("- [ ] Review traversal");
    expect(serialized).toContain("- [x] Mark visited");
    expect(serialized).toContain("```ts");
    expect(serialized).toContain("![Diagram](https://example.com/graph.png)");
  });
});
