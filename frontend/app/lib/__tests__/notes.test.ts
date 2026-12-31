import { describe, expect, it } from "vitest";
import { buildNotesMarkdown, parseNoteTags } from "~/lib/notes";
import type { VideoNote } from "~/lib/api";

const note: VideoNote = {
  id: 1,
  lessonId: 7,
  lessonTitle: "Graph Search",
  content: "**Breadth first search**\n\n- [ ] Visit adjacent nodes",
  tags: ["algorithms", "review"],
  timestamp: 65,
  createdAt: "2026-12-18T10:00:00Z",
};

describe("note utilities", () => {
  it("exports Markdown with actual line breaks and keeps note formatting", () => {
    const markdown = buildNotesMarkdown("Algorithms", [note]);
    expect(markdown).toContain("# Algorithms — Notes\n\n## Graph Search\n\n### 1:05");
    expect(markdown).toContain("**Breadth first search**\n\n- [ ] Visit adjacent nodes");
    expect(markdown).toContain("Tags: `algorithms`, `review`");
    expect(markdown).not.toContain("\\n");
  });

  it("normalizes comma-separated tags and removes duplicates", () => {
    expect(parseNoteTags(" graphs, review, GRAPHS ,, ")).toEqual(["graphs", "review"]);
  });
});
