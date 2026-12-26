import { describe, it, expect, vi, afterEach } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { InstancePanel } from "../InstancePanel";
import { Writeups } from "../Writeups";
import { CtfProgressCard } from "../CtfProgressCard";
import { api } from "~/lib/api";

vi.mock("~/lib/toast", () => ({ useToast: () => ({ success: vi.fn(), error: vi.fn() }) }));

afterEach(() => vi.restoreAllMocks());

describe("InstancePanel", () => {
  it("starts an instance and shows how to reach it", async () => {
    vi.spyOn(api, "getCtfInstance").mockResolvedValue({ instance: null });
    const start = vi.spyOn(api, "startCtfInstance").mockResolvedValue({
      instance: { status: "running", connection: "http://lab:4000", expires_at: new Date().toISOString() },
    });
    render(<InstancePanel slug="e" challengeId={1} live />);
    vi.spyOn(api, "getCtfInstance").mockResolvedValue({
      instance: { status: "running", connection: "http://lab:4000", expires_at: new Date().toISOString() },
    });
    fireEvent.click(screen.getByRole("button", { name: "Start instance" }));
    await waitFor(() => expect(screen.getByRole("link", { name: "http://lab:4000" })).toBeDefined());
    expect(start).toHaveBeenCalledWith("e", 1);
  });
});

describe("Writeups", () => {
  it("loads on demand and requires a minimum length", async () => {
    const get = vi.spyOn(api, "getCtfWriteups").mockResolvedValue({ can_read: false, can_write: true, writeups: [], mine: null });
    render(<Writeups slug="e" challengeId={1} />);
    expect(get).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "Writeups" }));
    await screen.findByLabelText("Your writeup");
    expect(screen.getByRole("button", { name: "Submit writeup" })).toHaveProperty("disabled", true);
    fireEvent.change(screen.getByLabelText("Your writeup"), { target: { value: "x".repeat(60) } });
    expect(screen.getByRole("button", { name: "Submit writeup" })).toHaveProperty("disabled", false);
  });
});

describe("CtfProgressCard", () => {
  it("renders nothing when the service is unavailable", async () => {
    const get = vi.spyOn(api, "getCtfProgress").mockRejectedValue(new Error("down"));
    const { container } = render(<MemoryRouter><CtfProgressCard /></MemoryRouter>);
    await waitFor(() => expect(get).toHaveBeenCalled());
    expect(container.innerHTML).toBe("");
  });

  it("shows score and badges", async () => {
    vi.spyOn(api, "getCtfProgress").mockResolvedValue({
      score: 120, solved: 2, first_bloods: 1, by_category: {}, recent: [], badges: [{ id: "first-solve", label: "First flag" }],
    });
    render(<MemoryRouter><CtfProgressCard /></MemoryRouter>);
    expect(await screen.findByText("First flag")).toBeDefined();
    expect(screen.getByText("120")).toBeDefined();
  });
});
