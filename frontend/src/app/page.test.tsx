import { renderToString } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";

vi.mock("@/lib/server-api", () => ({
  publicProjects: vi.fn(async () => ({ projects: [], error: false })),
}));
vi.mock("@/components/site-header", () => ({ SiteHeader: () => null }));
vi.mock("@/components/site-footer", () => ({ SiteFooter: () => null }));
vi.mock("@/components/hero-carousel", () => ({ HeroCarousel: () => null }));
vi.mock("@/components/project-explorer", () => ({
  ProjectExplorer: () => <h2>Projetos encontrados</h2>,
  ProjectInvite: () => null,
}));
vi.mock("@/components/page-retry", () => ({ PageRetry: () => null }));
vi.mock("@/components/cause-quiz", () => ({ CauseQuiz: () => null }));

import HomePage from "./page";

async function serverHtml(searchParams: Record<string, string | string[]>) {
  const container = document.createElement("div");
  container.innerHTML = renderToString(await HomePage({ searchParams: Promise.resolve(searchParams) }));
  return container;
}

describe("página inicial renderizada no servidor", () => {
  it("abre a descoberta de projetos antes da hidratação quando a URL pede ?explorar=projetos", async () => {
    const html = await serverHtml({ explorar: "projetos" });

    expect(html.querySelector(".discovery-viewport")).toHaveAttribute("data-exploring", "true");
    expect(html.querySelector("[data-projects-panel]")).toHaveAttribute("aria-hidden", "false");
    expect(html.querySelector("[data-projects-panel]")).not.toHaveAttribute("inert");
    expect(html.querySelector('[aria-label="Apresentação da SocialTrade"]')).toHaveAttribute("aria-hidden", "true");
  });

  it.each([
    ["sem parâmetro", {}],
    ["com outro valor", { explorar: "inicio" }],
    ["com o parâmetro repetido", { explorar: ["projetos", "projetos"] }],
  ])("mantém a apresentação inicial %s", async (_caso, searchParams) => {
    const html = await serverHtml(searchParams);

    expect(html.querySelector(".discovery-viewport")).toHaveAttribute("data-exploring", "false");
    expect(html.querySelector("[data-projects-panel]")).toHaveAttribute("aria-hidden", "true");
    expect(html.querySelector('[aria-label="Apresentação da SocialTrade"]')).toHaveAttribute("aria-hidden", "false");
  });
});
