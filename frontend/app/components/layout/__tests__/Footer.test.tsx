
import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { Footer } from "~/components/layout/Footer";
import { ThemeProvider } from "~/lib/theme";

function renderFooter(props: React.ComponentProps<typeof Footer> = {}) {
  return render(
    <MemoryRouter>
      <ThemeProvider>
        <Footer {...props} />
      </ThemeProvider>
    </MemoryRouter>
  );
}

describe("Footer Component", () => {
  it("renders default footer with columns, explore links, and contact information", () => {
    renderFooter();

    expect(screen.getByAltText("AlgoUniversity")).toBeInTheDocument();
    expect(screen.getByText("Explore")).toBeInTheDocument();
    expect(screen.getByText("Programs")).toBeInTheDocument();
    expect(screen.getByText("The journey")).toBeInTheDocument();
    expect(screen.getByText("Learning formats")).toBeInTheDocument();

    expect(screen.getByText("Questions")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "FAQ" })).toBeInTheDocument();
    expect(screen.queryByText("Cohort updates")).not.toBeInTheDocument();

    expect(screen.getByText("Contact")).toBeInTheDocument();
    expect(screen.getByText("contact@example.com")).toBeInTheDocument();

    expect(screen.getByText(/2026 AlgoQuest/i)).toBeInTheDocument();
    expect(screen.getByText("Learn with purpose. Build with people.")).toBeInTheDocument();
  });

  it("renders the contact email passed through props", () => {
    renderFooter({
      contact: {
        email: "help@algoquest.com",
        phone: "1234567890",
        footerTagline: "Learn with us",
      },
    });

    const emailLink = screen.getByRole("link", {
      name: "help@algoquest.com",
    });

    expect(emailLink).toHaveAttribute(
      "href",
      "mailto:help@algoquest.com"
    );
  });

  it("renders minimal variant when variant='minimal'", () => {
    renderFooter({ variant: "minimal" });

    expect(screen.getByText(/2026 AlgoQuest/i)).toBeInTheDocument();
    expect(screen.queryByText("Explore")).not.toBeInTheDocument();
    expect(screen.queryByText("Contact")).not.toBeInTheDocument();
  });
});
