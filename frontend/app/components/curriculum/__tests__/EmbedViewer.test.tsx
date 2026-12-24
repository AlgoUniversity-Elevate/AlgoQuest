import { describe, it, expect, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import { EmbedViewer, EMBED_SANDBOX_FLAGS } from "~/components/curriculum/EmbedViewer";

describe("EmbedViewer XSS isolation", () => {
  beforeEach(() => {
    localStorage.setItem("auth_token", "secret-jwt-token");
    document.cookie = "sessionid=secret-session-cookie";
  });

  it("isolates malicious embeds in sandboxed srcdoc iframe without parent access", () => {
    const payload = `<script>window.parent.localStorage.getItem("auth_token")</script><img src="https://example.com/a.png" onerror="alert(document.cookie)">`;
    const { container } = render(<EmbedViewer embeds={[{ id: 99, title: "Demo", embedHtml: payload, order: 0 }]} />);
    expect(screen.getByText("Demo")).toBeInTheDocument();
    expect(container.querySelectorAll("script, img, svg")).toHaveLength(0);
    const iframe = container.querySelector("iframe");
    expect(iframe).toHaveAttribute("sandbox", EMBED_SANDBOX_FLAGS);
    expect(iframe?.getAttribute("sandbox")).not.toMatch(/allow-same-origin|allow-top-navigation/);
    expect(iframe?.getAttribute("srcdoc")).toContain("script-src 'none'; object-src 'none'; base-uri 'none';");
    expect(localStorage.getItem("auth_token")).toBe("secret-jwt-token");
    expect(document.cookie).toContain("sessionid=secret-session-cookie");
  });

  it("skips empty embeds", () => {
    const { container } = render(<EmbedViewer embeds={[{ id: 100, title: "Empty", embedHtml: "   ", order: 0 }]} />);
    expect(container.querySelector("iframe")).toBeNull();
  });
});
