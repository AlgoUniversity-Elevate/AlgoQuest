// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useEffect, useRef, type RefObject } from "react";

const FOCUSABLE_SELECTOR = [
  "a[href]",
  "button:not([disabled])",
  "textarea:not([disabled])",
  "input:not([disabled]):not([type='hidden'])",
  "select:not([disabled])",
  "[tabindex]:not([tabindex='-1'])",
].join(", ");

function getFocusableElements(container: HTMLElement): HTMLElement[] {
  return Array.from(container.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTOR)).filter(
    (el) =>
      !el.hasAttribute("disabled") &&
      el.getAttribute("aria-hidden") !== "true" &&
      !el.closest("[hidden]") &&
      el.style.display !== "none"
  );
}

interface UseDialogFocusOptions {
  isOpen: boolean;
  containerRef: RefObject<HTMLElement | null>;
  initialFocusRef?: RefObject<HTMLElement | null>;
  onClose: () => void;
  closeOnEscape?: boolean;
  lockScroll?: boolean;
}

/**
 * Traps Tab focus within an open dialog, handles Escape to close,
 * sets initial focus, and restores focus to the trigger element on close.
 */
export function useDialogFocus({
  isOpen,
  containerRef,
  initialFocusRef,
  onClose,
  closeOnEscape = true,
  lockScroll = true,
}: UseDialogFocusOptions) {
  const onCloseRef = useRef(onClose);
  const closeOnEscapeRef = useRef(closeOnEscape);

  useEffect(() => {
    onCloseRef.current = onClose;
    closeOnEscapeRef.current = closeOnEscape;
  }, [onClose, closeOnEscape]);

  useEffect(() => {
    if (!isOpen) return;

    const previousActive =
      typeof document !== "undefined" ? (document.activeElement as HTMLElement | null) : null;
    const prevOverflow = typeof document !== "undefined" ? document.body.style.overflow : "";

    if (lockScroll && typeof document !== "undefined") {
      document.body.style.overflow = "hidden";
    }

    const container = containerRef.current;
    if (container) {
      const target = initialFocusRef?.current ?? getFocusableElements(container)[0] ?? container;
      if (!container.contains(document.activeElement) || initialFocusRef?.current) {
        target.focus();
      }
    }

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape" && closeOnEscapeRef.current) {
        e.preventDefault();
        onCloseRef.current();
        return;
      }

      if (e.key !== "Tab") return;
      const currentContainer = containerRef.current;
      if (!currentContainer) return;

      const focusables = getFocusableElements(currentContainer);
      if (focusables.length === 0) {
        e.preventDefault();
        currentContainer.focus();
        return;
      }

      const first = focusables[0];
      const last = focusables[focusables.length - 1];
      const active = document.activeElement as HTMLElement | null;

      if (e.shiftKey) {
        if (!active || active === first || !currentContainer.contains(active)) {
          e.preventDefault();
          last.focus();
        }
      } else if (!active || active === last || !currentContainer.contains(active)) {
        e.preventDefault();
        first.focus();
      }
    };

    window.addEventListener("keydown", handleKeyDown);

    return () => {
      window.removeEventListener("keydown", handleKeyDown);
      if (lockScroll && typeof document !== "undefined") {
        document.body.style.overflow = prevOverflow;
      }
      if (
        previousActive &&
        typeof previousActive.focus === "function" &&
        document.contains(previousActive)
      ) {
        previousActive.focus();
      }
    };
  }, [isOpen, containerRef, initialFocusRef, lockScroll]);
}
