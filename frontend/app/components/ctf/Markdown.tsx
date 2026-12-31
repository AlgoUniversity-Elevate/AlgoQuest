// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { Fragment, type ReactNode } from "react";
import { Target } from "lucide-react";

function inline(text: string, keyPrefix: string): ReactNode[] {
  const out: ReactNode[] = [];
  const re = /(`[^`]+`)|(\*\*[^*]+\*\*)|(\*[^*\n]+\*)|(!\[([^\]]*)\]\((https?:\/\/[^)\s]+)\))|(\[([^\]]+)\]\((https?:\/\/[^)\s]+)\))/g;
  let last = 0;
  let m: RegExpExecArray | null;
  let i = 0;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(text.slice(last, m.index));
    const key = `${keyPrefix}-${i++}`;
    const tok = m[0];
    if (m[1]) out.push(<code key={key} className="px-1 py-0.5 rounded bg-surface-3 font-mono text-[0.85em] break-all">{tok.slice(1, -1)}</code>);
    else if (m[2]) out.push(<strong key={key}>{tok.slice(2, -2)}</strong>);
    else if (m[3]) out.push(<em key={key}>{tok.slice(1, -1)}</em>);
    else if (m[4]) {
      out.push(<img key={key} src={m[6]} alt={m[5]} loading="lazy" referrerPolicy="no-referrer" className="my-2 max-h-96 max-w-full rounded-lg object-contain" />);
    } else if (m[7]) {
      out.push(<a key={key} href={m[9]} target="_blank" rel="noopener noreferrer nofollow" className="text-primary underline underline-offset-2">{m[8]}</a>);
    }
    last = m.index + tok.length;
  }
  if (last < text.length) out.push(text.slice(last));
  return out;
}

export function Markdown({ text, className = "" }: { text: string; className?: string }) {
  const blocks: ReactNode[] = [];
  const lines = text.replace(/\r\n/g, "\n").split("\n");
  let i = 0;
  let k = 0;
  while (i < lines.length) {
    const line = lines[i];
    if (line.startsWith("```")) {
      const code: string[] = [];
      i++;
      while (i < lines.length && !lines[i].startsWith("```")) code.push(lines[i++]);
      i++;
      blocks.push(
        <pre key={k++} className="p-3 rounded-lg bg-surface-3 border border-border overflow-x-auto text-xs font-mono"><code>{code.join("\n")}</code></pre>,
      );
    } else if (/^\s*[-*]\s+/.test(line)) {
      const items: { text: string; checked?: boolean }[] = [];
      while (i < lines.length && /^\s*[-*]\s+/.test(lines[i])) {
        const match = /^\s*[-*]\s+(?:\[([ xX])\]\s+)?(.*)$/.exec(lines[i++]);
        if (match) items.push({ text: match[2], checked: match[1] ? match[1].toLowerCase() === "x" : undefined });
      }
      const taskList = items.some((item) => item.checked !== undefined);
      blocks.push(
        <ul key={k++} className={`${taskList ? "list-none pl-0" : "list-disc pl-5"} space-y-1`}>
          {items.map((item, j) => (
            <li key={j} className={taskList ? "flex items-start gap-2" : ""}>
              {item.checked !== undefined && <input type="checkbox" checked={item.checked} readOnly disabled aria-label={item.text || "Checklist item"} className="mt-1 accent-primary" />}
              <span>{inline(item.text, `l${k}-${j}`)}</span>
            </li>
          ))}
        </ul>,
      );
    } else if (/^#{1,3}\s+/.test(line)) {
      blocks.push(
        <h4 key={k++} className="pt-1 text-[0.7rem] font-semibold uppercase tracking-wider text-muted border-t border-border/60 first:border-t-0 first:pt-0">
          {inline(line.replace(/^#{1,3}\s+/, ""), `h${k}`)}
        </h4>,
      );
      i++;
    } else if (line.trim() === "") {
      i++;
    } else {
      const para: string[] = [];
      while (i < lines.length && lines[i].trim() !== "" && !lines[i].startsWith("```") && !/^\s*[-*]\s+/.test(lines[i]) && !/^#{1,3}\s+/.test(lines[i])) para.push(lines[i++]);
      const body = <>{para.map((p, j) => <Fragment key={j}>{j > 0 && <br />}{inline(p, `p${k}-${j}`)}</Fragment>)}</>;
      // A "**Goal.**" lead paragraph (the convention used by the wargame levels) gets its own callout.
      if (/^\*\*Goal\.\*\*/.test(para[0] ?? "")) {
        blocks.push(
          <div key={k++} className="flex gap-2.5 rounded-lg border border-primary/30 bg-primary/5 px-3 py-2.5 text-foreground">
            <Target className="w-4 h-4 mt-0.5 shrink-0 text-primary" />
            <p>{body}</p>
          </div>,
        );
      } else {
        blocks.push(<p key={k++}>{body}</p>);
      }
    }
  }
  return <div className={`space-y-3 text-sm leading-relaxed text-muted ${className}`}>{blocks}</div>;
}
