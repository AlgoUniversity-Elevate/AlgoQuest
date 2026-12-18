import { useEffect } from "react";
import { EditorContent, useEditor } from "@tiptap/react";
import { noteEditorExtensions } from "~/lib/noteEditorExtensions";

interface MarkdownNoteEditorProps {
  value: string;
  onChange: (value: string) => void;
  rows?: number;
  placeholder?: string;
}

export function MarkdownNoteEditor({
  value,
  onChange,
  rows = 8,
  placeholder = "Write a note using Markdown…",
}: MarkdownNoteEditorProps) {
  const editor = useEditor({
    extensions: noteEditorExtensions,
    content: value,
    contentType: "markdown",
    immediatelyRender: false,
    editorProps: {
      attributes: {
        "aria-label": placeholder,
        class: "min-h-40 w-full px-3 py-2 text-sm text-foreground focus:outline-none",
        style: `min-height: ${rows * 1.5}rem`,
      },
    },
    onUpdate: ({ editor: currentEditor }) => {
      onChange(currentEditor.getMarkdown());
    },
  });

  useEffect(() => {
    if (!editor || editor.getMarkdown() === value) return;
    editor.commands.setContent(value, { contentType: "markdown", emitUpdate: false });
  }, [editor, value]);

  const toggleButtonClass = (active: boolean) =>
    `rounded px-2 py-1 text-xs hover:bg-surface-2 hover:text-foreground ${active ? "bg-primary/10 text-primary" : "text-muted"}`;

  const insertImage = () => {
    if (!editor) return;
    const src = window.prompt("Image URL");
    if (!src || !/^https?:\/\//i.test(src)) return;
    const alt = window.prompt("Image description (optional)") ?? "";
    editor.chain().focus().setImage({ src, alt }).run();
  };

  return (
    <div className="notes-editor overflow-hidden rounded-md border border-border bg-background focus-within:ring-1 focus-within:ring-primary">
      <div role="toolbar" aria-label="Markdown formatting" className="flex flex-wrap gap-1 border-b border-border p-2">
        <button type="button" aria-label="Heading 1" title="Heading 1" onClick={() => editor?.chain().focus().toggleHeading({ level: 1 }).run()} className={toggleButtonClass(editor?.isActive("heading", { level: 1 }) ?? false)}>H1</button>
        <button type="button" aria-label="Heading 2" title="Heading 2" onClick={() => editor?.chain().focus().toggleHeading({ level: 2 }).run()} className={toggleButtonClass(editor?.isActive("heading", { level: 2 }) ?? false)}>H2</button>
        <button type="button" aria-label="Bold" title="Bold" onClick={() => editor?.chain().focus().toggleBold().run()} className={toggleButtonClass(editor?.isActive("bold") ?? false)}><strong>B</strong></button>
        <button type="button" aria-label="Italic" title="Italic" onClick={() => editor?.chain().focus().toggleItalic().run()} className={toggleButtonClass(editor?.isActive("italic") ?? false)}><em>I</em></button>
        <button type="button" aria-label="Bullet list" title="Bullet list" onClick={() => editor?.chain().focus().toggleBulletList().run()} className={toggleButtonClass(editor?.isActive("bulletList") ?? false)}>Bullets</button>
        <button type="button" aria-label="Numbered list" title="Numbered list" onClick={() => editor?.chain().focus().toggleOrderedList().run()} className={toggleButtonClass(editor?.isActive("orderedList") ?? false)}>Numbered</button>
        <button type="button" aria-label="Checklist" title="Checklist" onClick={() => editor?.chain().focus().toggleTaskList().run()} className={toggleButtonClass(editor?.isActive("taskList") ?? false)}>Checklist</button>
        <button type="button" aria-label="Blockquote" title="Blockquote" onClick={() => editor?.chain().focus().toggleBlockquote().run()} className={toggleButtonClass(editor?.isActive("blockquote") ?? false)}>Quote</button>
        <button type="button" aria-label="Inline code" title="Inline code" onClick={() => editor?.chain().focus().toggleCode().run()} className={toggleButtonClass(editor?.isActive("code") ?? false)}>Code</button>
        <button type="button" aria-label="Code block" title="Code block" onClick={() => editor?.chain().focus().toggleCodeBlock().run()} className={toggleButtonClass(editor?.isActive("codeBlock") ?? false)}>Code block</button>
        <button type="button" aria-label="Link" title="Add link" onClick={() => {
          if (!editor) return;
          const href = window.prompt("Link URL");
          if (href && /^https?:\/\//i.test(href)) editor.chain().focus().extendMarkRange("link").setLink({ href }).run();
        }} className={toggleButtonClass(editor?.isActive("link") ?? false)}>Link</button>
        <button type="button" aria-label="Image" title="Insert image from URL" onClick={insertImage} className={toggleButtonClass(false)}>Image</button>
      </div>
      <EditorContent editor={editor} />
      <p className="border-t border-border px-3 py-1.5 text-xs text-muted">
        Rich-text editor with Markdown storage. Use the toolbar or Markdown shortcuts for formatting, code, checklists, links, and images.
      </p>
    </div>
  );
}
