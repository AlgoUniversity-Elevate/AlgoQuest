// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useState } from "react";
import { AlertTriangle, Terminal as TerminalIcon } from "lucide-react";

export function TerminalPanel() {
  const [failed, setFailed] = useState(false);

  return (
    <div className="h-full min-h-[320px] rounded-lg border border-border bg-black overflow-hidden flex flex-col">
      <div className="flex items-center gap-2 px-3 py-1.5 text-xs text-muted border-b border-border bg-surface-2 shrink-0">
        <TerminalIcon className="w-3.5 h-3.5" /> Wargame terminal
        <span className="ml-auto">Type the login name it asks for, e.g. <code className="text-foreground">arpanet0</code></span>
      </div>
      {failed ? (
        <div className="flex-1 flex flex-col items-center justify-center gap-2 text-center text-sm text-muted p-6">
          <AlertTriangle className="w-5 h-5" />
          <p>The in-page terminal isn't reachable right now.</p>
          <p>Use the SSH command above in your own terminal instead.</p>
        </div>
      ) : (
        <iframe
          title="AlgoQuest wargame terminal"
          src="/ctf-term/"
          className="flex-1 w-full bg-black"

          onError={() => setFailed(true)}
        />
      )}
    </div>
  );
}
