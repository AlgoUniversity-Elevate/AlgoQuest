// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useEffect, useState } from "react";
import { X, CheckCircle, AlertCircle } from "lucide-react";
import { useToast } from "~/lib/toast";

function ToastItem({
  id,
  message,
  variant,
  onRemove,
}: {
  id: string;
  message: string;
  variant: "success" | "error";
  onRemove: (id: string) => void;
}) {
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    const frame = requestAnimationFrame(() => setVisible(true));
    return () => cancelAnimationFrame(frame);
  }, []);

  return (
    <div
      className={`flex items-start gap-3 px-4 py-3 rounded-xl shadow-lg text-sm font-medium transition-all duration-300 ${
        visible ? "opacity-100 translate-y-0" : "opacity-0 translate-y-2"
      } ${
        variant === "success"
          ? "bg-emerald-900/90 border border-emerald-700 text-emerald-100"
          : "bg-red-900/90 border border-red-700 text-red-100"
      }`}
    >
      {variant === "success" ? (
        <CheckCircle className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
      ) : (
        <AlertCircle className="w-4 h-4 text-red-400 shrink-0 mt-0.5" />
      )}
      <span className="flex-1">{message}</span>
      <button
        onClick={() => onRemove(id)}
        className="shrink-0 opacity-60 hover:opacity-100 transition-opacity ml-1"
        aria-label="Dismiss notification"
      >
        <X className="w-3.5 h-3.5" />
      </button>
    </div>
  );
}

export function Toaster() {
  const { toasts, removeToast } = useToast();

  if (toasts.length === 0) return null;

  return (
    <div
      role="status"
      aria-live="polite"
      className="fixed bottom-4 right-4 z-50 flex flex-col gap-2 w-full max-w-sm pointer-events-none"
    >
      {toasts.map((toast) => (
        <div key={toast.id} className="pointer-events-auto">
          <ToastItem {...toast} onRemove={removeToast} />
        </div>
      ))}
    </div>
  );
}
