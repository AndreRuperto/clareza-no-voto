import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import RankingsPage from "./page";

const url = vi.hoisted(() => ({ busca: "" }));

vi.mock("next/navigation", () => ({
  useSearchParams: () => new URLSearchParams(url.busca),
  usePathname: () => "/rankings",
  useRouter: () => ({ replace: vi.fn(), push: vi.fn() }),
}));
vi.mock("@/components/navbar", () => ({ Navbar: () => null }));
vi.mock("@/components/footer", () => ({ Footer: () => null }));
vi.mock("@/lib/api", () => ({
  fetchRankingGastos: vi.fn().mockResolvedValue([]),
  fetchRankingPresenca: vi.fn().mockResolvedValue([]),
  fetchRankingExtra: vi.fn().mockResolvedValue([]),
  fetchUniversoRankings: vi.fn().mockResolvedValue({ deputado: 0, senador: 0 }),
}));

describe("nota do ranking de fidelidade", () => {
  beforeEach(() => { url.busca = "aba=fidelidade"; });

  it("avisa que usa o partido atual e que a troca de partido distorce o número", async () => {
    render(<RankingsPage />);
    expect(await screen.findByText(/usa o partido atual/)).toHaveTextContent(
      /quem trocou de partido, o número sai distorcido/,
    );
  });

  it("não põe o aviso nos outros rankings", async () => {
    url.busca = "aba=presenca";
    render(<RankingsPage />);
    expect(await screen.findByText(/Sessões deliberativas do plenário/)).not.toHaveTextContent(/distorcido/);
  });
});
