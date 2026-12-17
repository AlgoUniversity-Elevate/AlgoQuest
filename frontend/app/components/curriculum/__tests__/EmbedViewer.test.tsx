import { describe, it, expect, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import {
  EmbedViewer,
  EMBED_SANDBOX_FLAGS,
  buildSandboxedEmbedDoc,
  sanitizeClientEmbedHtml,
} from "~/components/curriculum/EmbedViewer";

describe("EmbedViewer XSS isolation", () => {
  beforeEach(() => {
    localStorage.clear();
    localStorage.setItem("auth_token", "secret-jwt-token");
    document.cookie = "sessionid=secret-session-cookie";
  });

  it("renders embeds inside a sandboxed iframe without allow-same-origin or allow-top-navigation", () => {
    const { container } = render(
      <EmbedViewer
        embeds={[
          {
            id: 1,
            title: "Loom Demo",
            embedHtml: '<iframe src="https://www.loom.com/embed/abc123"></iframe>',
            order: 0,
          },
        ]}
      />
    );

    expect(screen.getByText("Loom Demo")).toBeInTheDocument();

    const iframe = container.querySelector("iframe");
    expect(iframe).not.toBeNull();
    expect(iframe).toHaveAttribute("sandbox", EMBED_SANDBOX_FLAGS);
    expect(iframe?.getAttribute("sandbox")).not.toContain("allow-same-origin");
    expect(iframe?.getAttribute("sandbox")).not.toContain("allow-top-navigation");
    expect(iframe).toHaveAttribute("srcdoc");
  });

  it("never injects embed HTML into the parent DOM and strips malicious payloads from srcdoc", () => {
    const maliciousPayload = [
      `<script>window.parent.localStorage.getItem("auth_token"); window.exfil = document.cookie;</script>`,
      `<img src="https://example.com/pixel.png" onerror="window.parent.localStorage.clear()" />`,
      `<svg onload="alert(document.cookie)"></svg>`,
      `<iframe src="javascript:alert(1)" srcdoc="<script>alert(1)</script>" sandbox="allow-same-origin"></iframe>`,
      `<a href="javascript:alert(1)">Click</a>`,
      `<form><input name="x" /><button>Steal</button></form>`,
    ].join("");

    const { container } = render(
      <EmbedViewer
        embeds={[
          {
            id: 99,
            title: "Malicious Embed",
            embedHtml: maliciousPayload,
            order: 0,
          },
        ]}
      />
    );

    // Parent DOM must contain only our outer sandboxed iframe, never embedded imgs/svgs/scripts.
    expect(container.querySelectorAll("script")).toHaveLength(0);
    expect(container.querySelectorAll("img")).toHaveLength(0);
    expect(container.querySelectorAll("svg")).toHaveLength(0);
    expect(container.querySelectorAll("iframe")).toHaveLength(1);

    const srcDoc = container.querySelector("iframe")?.getAttribute("srcdoc") ?? "";
    expect(srcDoc).toContain("script-src 'none'");
    expect(srcDoc.toLowerCase()).not.toContain("<script");
    expect(srcDoc.toLowerCase()).not.toContain("onerror");
    expect(srcDoc.toLowerCase()).not.toContain("onload");
    expect(srcDoc.toLowerCase()).not.toContain("javascript:");
    expect(srcDoc.toLowerCase()).not.toContain("allow-same-origin");
    expect(srcDoc.toLowerCase()).not.toContain("<form");
    expect(srcDoc.toLowerCase()).not.toContain("<input");
    expect(srcDoc.toLowerCase()).not.toContain("<button");

    // Parent storage & cookies remain untouched.
    expect(localStorage.getItem("auth_token")).toBe("secret-jwt-token");
    expect(document.cookie).toContain("sessionid=secret-session-cookie");
  });

  it("sanitizeClientEmbedHtml preserves safe HTTPS embeds and enforces rel=noopener noreferrer", () => {
    const cleaned = sanitizeClientEmbedHtml(
      '<p>Read <a href="https://example.com" target="_blank">docs</a></p>' +
        '<iframe src="https://www.figma.com/embed?embed_host=share"></iframe>'
    );
    expect(cleaned).toContain('href="https://example.com"');
    expect(cleaned).toContain('rel="noopener noreferrer"');
    expect(cleaned).toContain('src="https://www.figma.com/embed?embed_host=share"');

    const doc = buildSandboxedEmbedDoc(cleaned, "light");
    expect(doc).toContain("color:#09090b");
    expect(doc).toContain("Content-Security-Policy");
  });
});
