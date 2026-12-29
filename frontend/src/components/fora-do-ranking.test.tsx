import { render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ForaDoRanking } from "./fora-do-ranking";
import { RankingTable, type RankingItem } from "./ranking-table";
import { fetchUniversoRankings } from "@/lib/api";

vi.mock("@/lib/api", () => ({ fetchUniversoRankings: vi.fn() }));
const universo = vi.mocked(fetchUniversoRankings);

const item = (id: number, total: number | null, cargo_atual = "deputado"): RankingItem =>
  ({ id, nome: `P${id}`, partido: "X", estado: "SP", cargo_atual, total });

beforeEach(() => {
  universo.mockReset().mockResolvedValue({ deputado: 5, senador: 3 });
});

describe("ForaDoRanking", () => {
  it("conta quem está em exercício e não tem dado; ex-parlamentar da lista não entra na conta", async () => {
    render(<ForaDoRanking consulta="gastos|uf=SP&limit=1000" valueKey="total"
      lista={[item(1, 10), item(2, 0), item(3, 7, "senador"), item(4, 9, "ex-deputado"), item(5, null)]} />);
    // 8 em exercício; 3 com dado (o zero é dado)
    expect(await screen.findByText("5")).toBeInTheDocument();
    expect(screen.getByText(/de 8 parlamentares em exercício ficaram fora da mediana/)).toHaveTextContent("Sem dado não conta como zero");
    expect(universo).toHaveBeenCalledWith("uf=SP");
  });

  it("em fidelidade só conta deputados: o Senado não publica a orientação", async () => {
    render(<ForaDoRanking consulta="fidelidade|limit=1000" valueKey="total" lista={[item(1, 90)]} />);
    expect(await screen.findByText(/de 5 deputados em exercício/)).toHaveTextContent(/^4 de 5/);
  });

  it("ninguém de fora: não mostra nada", async () => {
    universo.mockResolvedValue({ deputado: 1, senador: 0 });
    const { container } = render(<ForaDoRanking consulta="gastos|limit=1000" valueKey="total" lista={[item(1, 90)]} />);
    await waitFor(() => expect(universo).toHaveBeenCalled());
    expect(container).toBeEmptyDOMElement();
  });

  it("contagem que falha é dita, não vira 'ninguém'", async () => {
    universo.mockRejectedValue(new Error("HTTP 502"));
    render(<ForaDoRanking consulta="gastos|limit=1000" valueKey="total" lista={[item(1, 90)]} />);
    expect(await screen.findByText(/Não foi possível contar/)).toBeInTheDocument();
  });
});

describe("RankingTable: ausente não é zero", () => {
  const tabela = (dados: RankingItem[]) => render(<RankingTable data={dados} valueKey="total" valueLabel="Total" />);

  it("valor ausente fica fora da mediana e vai para o fim", () => {
    tabela([item(1, null), item(2, 10), item(3, 30), item(4, null)]);
    expect(screen.getByText(/mediana/, { selector: "caption" })).toHaveTextContent("mediana 20");
    const linhas = screen.getAllByRole("row").slice(1).map((l) => l.textContent);
    expect(linhas[0]).toContain("P3");
    expect(linhas[3]).toContain("Sem dado");
  });

  it("zero da fonte conta como zero", () => {
    tabela([item(1, 0), item(2, 10), item(3, 0)]);
    expect(screen.getByText(/mediana/, { selector: "caption" })).toHaveTextContent("mediana 0");
    expect(screen.queryByText("Sem dado")).not.toBeInTheDocument();
  });
});
