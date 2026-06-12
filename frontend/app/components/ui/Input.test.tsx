import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { Input } from "./Input";

describe("Input", () => {
  it("renders with label", () => {
    render(<Input label="Email" name="email" />);
    expect(screen.getByLabelText("Email")).toBeInTheDocument();
  });

  it("shows error message", () => {
    render(<Input label="Email" error="Required field" name="email" />);
    expect(screen.getByText("Required field")).toBeInTheDocument();
  });

  it("shows helper text when no error", () => {
    render(<Input helperText="We never share your email" name="email" />);
    expect(screen.getByText("We never share your email")).toBeInTheDocument();
  });

  it("hides helper text when error is present", () => {
    render(
      <Input
        helperText="Helper"
        error="Invalid"
        name="email"
      />
    );
    expect(screen.queryByText("Helper")).not.toBeInTheDocument();
    expect(screen.getByText("Invalid")).toBeInTheDocument();
  });

  it("applies error border class", () => {
    render(<Input error="Bad" name="field" />);
    expect(screen.getByRole("textbox").className).toContain("border-red-500");
  });
});
