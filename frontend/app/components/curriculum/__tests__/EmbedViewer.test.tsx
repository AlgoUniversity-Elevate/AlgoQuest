import { describe, it, expect, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import { EmbedViewer, EMBED_SANDBOX_FLAGS, sanitizeClientEmbedHtml } from "~/components/curriculum/EmbedViewer";

describe("EmbedViewer XSS isolation", () => {
  beforeEach(() => {
    localStorage.clear();
    localStorage.setItem("auth_token", "secret-jwt-token");
    document.cookie = "sessionid=secret-session-cookie";
  });

  it("isolates embeds in a strict sandboxed srcdoc iframe and strips malicious payloads", () => {
    const maliciousPayload = [
      `<script>window.parent.localStorage.getItem("auth_token"); window.exfil = document.cookie;</script>`,
      `<img src="https://example.com/pixel.png" onerror="window.parent.localStorage.clear()" />`,
      `<svg onload="alert(document.cookie)"></svg>`,
      `<iframe src="javascript:alert(1)" srcdoc="<script>alert(1)</script>" sandbox="allow-same-origin"></iframe>`,
      `<a href="javascript:alert(1)">Click</a>`,
      `<form><input name="x" /><button>Steal</button></form>`,
    ].join("");

    const { container } = render(
      <EmbedViewer embeds={[{ id: 99, title: "Malicious Embed", embedHtml: maliciousPayload, order: 0 }]} />
    );

    expect(screen.getByText("Malicious Embed")).toBeInTheDocument();
    expect(container.querySelectorAll("script, img, svg")).toHaveLength(0);

    const iframe = container.querySelector("iframe");
    expect(iframe).toHaveAttribute("sandbox", EMBED_SANDBOX_FLAGS);
    expect(iframe?.getAttribute("sandbox")).not.toContain("allow-same-origin");
    expect(iframe?.getAttribute("sandbox")).not.toContain("allow-top-navigation");

    const srcDoc = (iframe?.getAttribute("srcdoc") ?? "").toLowerCase();
    expect(srcDoc).toContain("script-src 'none'");
    for (const bad of ["<script", "onerror", "onload", "javascript:", "allow-same-origin", "<form", "<input", "<button"]) {
      expect(srcDoc).not.toContain(bad);
    }

    expect(localStorage.getItem("auth_token")).toBe("secret-jwt-token");
    expect(document.cookie).toContain("sessionid=secret-session-cookie");
  });

  it("preserves safe HTTPS embeds, enforces rel=noopener noreferrer, and skips script-only embeds", () => {
    const cleaned = sanitizeClientEmbedHtml(
      '<p><a href="https://example.com" target="_blank">docs</a></p>' +
        '<iframe src="https://www.loom.com/embed/abc123"></iframe>'
    );
    expect(cleaned).toContain('href="https://example.com"');
    expect(cleaned).toContain('rel="noopener noreferrer"');
    expect(cleaned).toContain('src="https://www.loom.com/embed/abc123"');

    const { container } = render(
      <EmbedViewer embeds={[{ id: 100, title: "Script Only", embedHtml: "<script>alert(1)</script>", order: 0 }]} />
    );
    expect(container.querySelector("iframe")).toBeNull();
  });
});
