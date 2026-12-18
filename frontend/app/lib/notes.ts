import type { VideoNote } from "./api";

export function parseNoteTags(value: string): string[] {
  const seen = new Set<string>();
  return value
    .split(",")
    .map((tag) => tag.trim())
    .filter((tag) => {
      if (!tag || seen.has(tag.toLocaleLowerCase())) return false;
      seen.add(tag.toLocaleLowerCase());
      return true;
    })
    .slice(0, 20)
    .map((tag) => tag.slice(0, 40));
}

export function formatNoteTimestamp(seconds: number): string {
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const remainder = Math.floor(seconds % 60);
  if (hours > 0) {
    return `${hours}:${minutes.toString().padStart(2, "0")}:${remainder.toString().padStart(2, "0")}`;
  }
  return `${minutes}:${remainder.toString().padStart(2, "0")}`;
}

export function groupNotesByLesson(notes: VideoNote[]) {
  const groups = new Map<number, { lessonId: number; lessonTitle: string; notes: VideoNote[] }>();
  for (const note of notes) {
    let group = groups.get(note.lessonId);
    if (!group) {
      group = { lessonId: note.lessonId, lessonTitle: note.lessonTitle, notes: [] };
      groups.set(note.lessonId, group);
    }
    group.notes.push(note);
  }
  return Array.from(groups.values());
}

export function buildNotesMarkdown(cohortName: string, notes: VideoNote[], lessonTitle?: string): string {
  const groups = groupNotesByLesson(notes);
  const sections = groups.map((group) => {
    const heading = lessonTitle ? "" : `## ${group.lessonTitle}\n\n`;
    const entries = group.notes.map((note) => {
      const tags = note.tags.length ? `\n\nTags: ${note.tags.map((tag) => `\`${tag}\``).join(", ")}` : "";
      return `### ${formatNoteTimestamp(note.timestamp)}\n\n${note.content}${tags}`;
    });
    return `${heading}${entries.join("\n\n")}`;
  });
  const title = lessonTitle ? `${cohortName} — ${lessonTitle} Notes` : `${cohortName} — Notes`;
  return `# ${title}\n\n${sections.join("\n\n")}\n`;
}
