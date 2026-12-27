import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { TabNoticias } from "./tab-noticias";
import { TabPresenca } from "./tab-presenca";
import { TabPromessas } from "./tab-promessas";
import { fetchNoticias, fetchPresenca, fetchPromessas } from "@/lib/api";

vi.mock("@/lib/api", () => ({ fetchNoticias: vi.fn(), fetchPresenca: vi.fn(), fetchPromessas: vi.fn() }));

const ABAS = [
  { nome: "presença", Aba: TabPresenca, buscar: vi.mocked(fetchPresenca), nada: { itens: [], total: 0 }, vazio: "Nenhuma presença registrada" },
  { nome: "promessas", Aba: TabPromessas, buscar: vi.mocked(fetchPromessas), nada: [], vazio: "Nenhuma promessa cadastrada" },
  { nome: "notícias", Aba: TabNoticias, buscar: vi.mocked(fetchNoticias), nada: [], vazio: "Nenhuma notícia encontrada" },
];

beforeEach(() => ABAS.forEach((a) => a.buscar.mockReset()));

describe.each(ABAS)("aba de $nome: falha não vira lista vazia", ({ Aba, buscar, nada, vazio }) => {
  it("a fonte respondeu e não há nada", async () => {
    buscar.mockResolvedValueOnce(nada as never);
    render(<Aba politicoId={1} />);
    expect(await screen.findByText(vazio)).toBeInTheDocument();
  });

  it("a fonte falhou: diz isso e tenta de novo", async () => {
    buscar.mockRejectedValueOnce(new Error("HTTP 500")).mockResolvedValueOnce(nada as never);
    render(<Aba politicoId={1} />);
    expect(await screen.findByText("Não foi possível consultar agora")).toBeInTheDocument();
    expect(screen.queryByText(vazio)).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Tentar novamente" }));
    expect(await screen.findByText(vazio)).toBeInTheDocument();
  });
});

describe("aba de notícias: carregar mais", () => {
  it("falha na página seguinte mantém as que já vieram e avisa", async () => {
    const pagina = Array.from({ length: 20 }, (_, i) => ({
      id: i, titulo: `Notícia ${i}`, descricao: null, fonte: null, url: "https://exemplo.test", data_publicacao: null,
    }));
    vi.mocked(fetchNoticias).mockResolvedValueOnce(pagina as never).mockRejectedValueOnce(new Error("HTTP 500"));
    render(<TabNoticias politicoId={1} />);
    await userEvent.click(await screen.findByRole("button", { name: "Carregar mais" }));
    expect(await screen.findByText(/Não foi possível carregar mais notícias/)).toBeInTheDocument();
    expect(screen.getByText("Notícia 0")).toBeInTheDocument();
  });
});
