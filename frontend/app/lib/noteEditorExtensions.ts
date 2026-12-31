import { TaskItem, TaskList } from "@tiptap/extension-list";
import Image from "@tiptap/extension-image";
import { Markdown } from "@tiptap/markdown";
import StarterKit from "@tiptap/starter-kit";

export const noteEditorExtensions = [
  StarterKit,
  TaskList,
  TaskItem.configure({ nested: true }),
  Image.configure({
    allowBase64: false,
    HTMLAttributes: {
      class: "my-2 max-h-96 max-w-full rounded-lg object-contain",
      referrerpolicy: "no-referrer",
    },
  }),
  Markdown.configure({
    markedOptions: { gfm: true },
  }),
];
