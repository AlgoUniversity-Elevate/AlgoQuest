// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0

interface DocumentPictureInPictureWindow extends Window {
  document: Document;
}

interface DocumentPictureInPictureApi {
  requestWindow(options: { width: number; height: number }): Promise<DocumentPictureInPictureWindow>;
}

export async function openWatermarkedPictureInPicture(
  wrapper: HTMLElement,
): Promise<{ window: DocumentPictureInPictureWindow; restore: () => void } | null> {
  const api = (window as Window & { documentPictureInPicture?: DocumentPictureInPictureApi })
    .documentPictureInPicture;
  const originalParent = wrapper.parentNode;
  if (!api?.requestWindow || !originalParent) return null;

  const originalNextSibling = wrapper.nextSibling;
  const originalStyle = wrapper.getAttribute("style");
  const pipWindow = await api.requestWindow({
    width: Math.max(480, wrapper.clientWidth || 480),
    height: Math.max(270, wrapper.clientHeight || 270),
  });
  const pipDocument = pipWindow.document;

  document.querySelectorAll<HTMLStyleElement | HTMLLinkElement>('style, link[rel="stylesheet"]').forEach((style) => {
    pipDocument.head.append(style.cloneNode(true));
  });
  pipDocument.body.style.cssText =
    "margin:0;min-height:100vh;background:#000;display:flex;align-items:center;justify-content:center;";
  wrapper.style.width = "100%";
  pipDocument.body.append(wrapper);

  let restored = false;
  const restore = () => {
    if (restored) return;
    restored = true;
    if (originalParent.isConnected) {
      originalParent.insertBefore(
        wrapper,
        originalNextSibling?.parentNode === originalParent ? originalNextSibling : null,
      );
    }
    if (originalStyle === null) wrapper.removeAttribute("style");
    else wrapper.setAttribute("style", originalStyle);
  };
  pipWindow.addEventListener("pagehide", restore, { once: true });

  return { window: pipWindow, restore };
}

export function supportsWatermarkedPictureInPicture(): boolean {
  return typeof window !== "undefined" &&
    Boolean(
      (window as Window & { documentPictureInPicture?: DocumentPictureInPictureApi })
        .documentPictureInPicture?.requestWindow,
    );
}

export function getResumePosition(
  localPosition: number,
  remotePosition: number,
  duration: number,
): number | null {
  if (!Number.isFinite(duration) || duration <= 0) return null;

  const positions = [localPosition, remotePosition].filter(
    (position) => Number.isFinite(position) && position > 0 && position < duration,
  );
  return positions.length ? Math.max(...positions) : null;
}

export function isOutsideResumeTolerance(currentPosition: number, resumePosition: number): boolean {
  return !Number.isFinite(currentPosition) || Math.abs(currentPosition - resumePosition) > 5;
}
