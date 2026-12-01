import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { DiscoveryLanding } from "./discovery-landing";

vi.mock("@/components/hero-carousel", () => ({
  HeroCarousel: () => <div aria-label="Imagens de projetos" />,
}));
vi.mock("@/components/project-explorer", () => ({
  ProjectExplorer: () => <div />,
  ProjectInvite: () => null,
}));
vi.mock("@/components/page-retry", () => ({ PageRetry: () => null }));
vi.mock("@/components/cause-quiz", () => ({ CauseQuiz: () => null }));

describe("apresentação inicial", () => {
  it("mantém o destaque principal, amplia o título e remove os textos auxiliares", () => {
    render(<DiscoveryLanding projects={[]} error={false} />);

    const title = screen.getByRole("heading", {
      name: "Apoiar uma causa. Transformar uma realidade.",
    });
    expect(title).toHaveClass("discovery-title");
    expect(screen.getByRole("button", { name: /Encontrar um projeto/ })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Sou um projeto social" })).toBeInTheDocument();
    expect(screen.queryByText(/Aproximamos empresas, pessoas e projetos sociais/)).not.toBeInTheDocument();
    expect(screen.queryByText("Para quem quer apoiar")).not.toBeInTheDocument();
    expect(screen.queryByText("Para projetos sociais")).not.toBeInTheDocument();
  });

  it("começa na descoberta de projetos quando aberta diretamente e permite voltar ao início", () => {
    const { container } = render(<DiscoveryLanding projects={[]} error={false} initialExploring />);
    const viewport = container.querySelector(".discovery-viewport");
    const projects = screen.getByRole("region", { name: "Explorar projetos sociais" });
    const hero = container.querySelector('[aria-label="Apresentação da SocialTrade"]');

    expect(viewport).toHaveAttribute("data-exploring", "true");
    expect(projects).toHaveAttribute("aria-hidden", "false");
    expect(hero).toHaveAttribute("aria-hidden", "true");
    expect(document.documentElement.dataset.exploringProjects).toBe("true");

    fireEvent.click(screen.getByRole("button", { name: "Voltar ao início" }));

    expect(viewport).toHaveAttribute("data-exploring", "false");
    expect(hero).toHaveAttribute("aria-hidden", "false");
    expect(document.documentElement.dataset.exploringProjects).toBe("false");
  });
});
