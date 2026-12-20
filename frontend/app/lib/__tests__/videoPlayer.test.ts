import { afterEach, describe, expect, it, vi } from "vitest";
import {
  getResumePosition,
  isOutsideResumeTolerance,
  openWatermarkedPictureInPicture,
} from "~/lib/videoPlayer";

describe("video player resume position", () => {
  it("chooses the latest valid saved position and seeks only when outside the 5-second tolerance", () => {
    const resumePosition = getResumePosition(31.5, 42, 120);

    expect(resumePosition).toBe(42);
    expect(isOutsideResumeTolerance(37, resumePosition)).toBe(false);
    expect(isOutsideResumeTolerance(36.9, resumePosition)).toBe(true);
  });

  it("ignores invalid and out-of-range positions", () => {
    expect(getResumePosition(0, Number.NaN, 120)).toBeNull();
    expect(getResumePosition(121, 119, 120)).toBe(119);
    expect(getResumePosition(5, 10, 0)).toBeNull();
  });
});

describe("watermarked picture-in-picture", () => {
  afterEach(() => {
    Reflect.deleteProperty(window, "documentPictureInPicture");
    document.querySelectorAll("style").forEach((style) => {
      if (style.textContent?.includes(".watermark-test")) style.remove();
    });
  });

  it("moves the watermark with the player, copies styles, and restores the original DOM position", async () => {
    const pipDocument = document.implementation.createHTMLDocument("Picture in picture");
    const listeners = new Map<string, EventListener>();
    const pipWindow = {
      document: pipDocument,
      addEventListener: vi.fn((type: string, listener: EventListener) => {
        listeners.set(type, listener);
      }),
    } as unknown as Window;
    const requestWindow = vi.fn().mockResolvedValue(pipWindow);
    Object.defineProperty(window, "documentPictureInPicture", {
      configurable: true,
      value: { requestWindow },
    });

    const stylesheet = document.createElement("style");
    stylesheet.textContent = ".watermark-test { color: white; }";
    document.head.append(stylesheet);

    const parent = document.createElement("div");
    const wrapper = document.createElement("div");
    const watermark = document.createElement("canvas");
    watermark.dataset.watermark = "1";
    const followingSibling = document.createElement("span");
    wrapper.append(watermark);
    parent.append(wrapper, followingSibling);
    document.body.append(parent);
    wrapper.style.height = "200px";

    const session = await openWatermarkedPictureInPicture(wrapper);

    expect(session).not.toBeNull();
    expect(wrapper.ownerDocument).toBe(pipDocument);
    expect(wrapper.querySelector("[data-watermark]")).toBe(watermark);
    expect(pipDocument.head.querySelector("style")?.textContent).toContain(".watermark-test");
    expect(wrapper.style.width).toBe("100%");

    listeners.get("pagehide")?.(new Event("pagehide"));

    expect(wrapper.parentNode).toBe(parent);
    expect(wrapper.nextSibling).toBe(followingSibling);
    expect(wrapper.getAttribute("style")).toBe("height: 200px;");
    parent.remove();
  });
});
