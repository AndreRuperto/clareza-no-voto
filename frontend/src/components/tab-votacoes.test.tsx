import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { TabVotacoes } from "./tab-votacoes";
import { fetchVotacoes } from "@/lib/api";

vi.mock("@/lib/api", () => ({ fetchVotacoes: vi.fn() }));

const votacoes = vi.mocked(fetchVotacoes);

function pagina(id: number, titulo: string, total = 15) {
  return {
    itens: [{ id, descricao: titulo, resumo_simples: titulo, data: "2025-05-01", casa: "camara", resultado: "aprovado", voto: "sim" }],
    total,
    resumo: { por_voto: { sim: total, nao: 0, abstencao: 0, outro: 0 } },
  };
}

beforeEach(() => votacoes.mockReset());

describe("TabVotacoes: erro não vira ausência", () => {
  it("erro na primeira carga mostra falha, não 'Nenhuma votação registrada'", async () => {
    votacoes.mockRejectedValueOnce(new Error("HTTP 502"));
    render(<TabVotacoes politicoId={1} />);

    expect(await screen.findByText("Não foi possível consultar agora")).toBeInTheDocument();
    expect(screen.queryByText("Nenhuma votação registrada")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Tentar novamente" })).toBeInTheDocument();
  });

  it("resposta vazia continua dizendo que não há votação", async () => {
    votacoes.mockResolvedValue({ itens: [], total: 0, resumo: { por_voto: { sim: 0, nao: 0, abstencao: 0, outro: 0 } } } as never);
    render(<TabVotacoes politicoId={1} />);

    expect(await screen.findByText("Nenhuma votação registrada")).toBeInTheDocument();
  });

  it("erro na página 2 não mostra os votos da página 1 sob 'página 2'", async () => {
    votacoes.mockResolvedValueOnce(pagina(1, "Votação da página um") as never).mockRejectedValueOnce(new Error("HTTP 502"));
    render(<TabVotacoes politicoId={1} />);

    await screen.findByText("Votação da página um");
    await userEvent.click(screen.getByRole("button", { name: /Próximo/ }));

    expect(await screen.findByText("Não foi possível carregar a página 2 agora")).toBeInTheDocument();
    expect(screen.queryByText("Votação da página um")).not.toBeInTheDocument();
    expect(screen.getByText("2 de 2")).toBeInTheDocument();
    // Dá para voltar para a página que funcionou
    expect(screen.getByRole("button", { name: /Anterior/ })).toBeEnabled();
  });

  it("tentar de novo na página 2 carrega a página 2", async () => {
    votacoes
      .mockResolvedValueOnce(pagina(1, "Votação da página um") as never)
      .mockRejectedValueOnce(new Error("HTTP 502"))
      .mockResolvedValueOnce(pagina(2, "Votação da página dois") as never);
    render(<TabVotacoes politicoId={1} />);

    await screen.findByText("Votação da página um");
    await userEvent.click(screen.getByRole("button", { name: /Próximo/ }));
    await userEvent.click(await screen.findByRole("button", { name: "Tentar novamente" }));

    expect(await screen.findByText("Votação da página dois")).toBeInTheDocument();
    expect(votacoes).toHaveBeenLastCalledWith(1, 2, 10);
  });

  it("trocar de parlamentar não mostra os votos do anterior enquanto carrega", async () => {
    votacoes.mockResolvedValueOnce(pagina(1, "Voto do primeiro") as never).mockReturnValueOnce(new Promise(() => {}) as never);
    const { rerender } = render(<TabVotacoes politicoId={1} />);
    await screen.findByText("Voto do primeiro");

    rerender(<TabVotacoes politicoId={2} />);

    expect(screen.queryByText("Voto do primeiro")).not.toBeInTheDocument();
    expect(screen.getByText("Carregando votações...")).toBeInTheDocument();
  });
});

describe("TabVotacoes: resumo", () => {
  function comResumo(por_voto: { sim: number; nao: number; abstencao: number; outro: number }) {
    const total = Object.values(por_voto).reduce((a, b) => a + b, 0);
    votacoes.mockResolvedValueOnce({ ...pagina(1, "Matéria X", total), resumo: { por_voto } } as never);
    render(<TabVotacoes politicoId={1} />);
    return screen.findByText("Matéria X");
  }

  it("a legenda soma o total: a faixa cinza também tem nome", async () => {
    await comResumo({ sim: 132, nao: 43, abstencao: 2, outro: 277 });

    const legenda = screen.getByRole("list", { name: "Resumo dos registros" });
    const numeros = within(legenda).getAllByRole("listitem").map((li) => Number(li.textContent?.match(/\d+$/)?.[0]));
    expect(numeros).toEqual([132, 43, 2, 277]);
    expect(screen.getByText("454")).toBeInTheDocument();
    expect(within(legenda).getByText(/Outros: 277/)).toBeInTheDocument();
    expect(screen.getByText(/voto secreto/)).toBeInTheDocument();
  });

  it("não chama de voto o que inclui ausência e licença", async () => {
    await comResumo({ sim: 1, nao: 0, abstencao: 0, outro: 1 });

    expect(screen.getByText(/registros no total/)).toBeInTheDocument();
    expect(screen.queryByText(/votos no total/)).not.toBeInTheDocument();
  });

  it("sem outros registros, a legenda não fala deles", async () => {
    await comResumo({ sim: 685, nao: 392, abstencao: 0, outro: 0 });

    expect(screen.queryByText(/Outros/)).not.toBeInTheDocument();
    expect(screen.queryByText(/voto secreto/)).not.toBeInTheDocument();
  });
});
