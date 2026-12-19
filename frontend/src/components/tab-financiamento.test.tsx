import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { TabFinanciamento } from "./tab-financiamento";
import { fetchFinanciamento } from "@/lib/api";

vi.mock("@/lib/api", () => ({ fetchFinanciamento: vi.fn() }));

const financiamento = vi.mocked(fetchFinanciamento);

const CAMPANHA = {
  id: 1, politico_id: 1, ano_eleicao: 2022, cargo_disputado: "deputado federal", numero_candidato: 1234,
  total_receitas: 1000, total_despesas: 900, doacoes_pf: null, doacoes_pj: null, fundo_partidario: null,
  fundo_eleitoral: null, limite_gastos: null, divida_campanha: null, bens_declarados: null,
  situacao_candidatura: null, fonte_url: null,
};

beforeEach(() => financiamento.mockReset());

describe("TabFinanciamento", () => {
  it("falha na consulta não vira ausência de dados e permite tentar de novo", async () => {
    financiamento.mockRejectedValueOnce(new Error("HTTP 502"));
    render(<TabFinanciamento politicoId={1} />);
    expect(await screen.findByText("Não foi possível consultar agora")).toBeInTheDocument();
    expect(screen.queryByText("Nenhum dado de financiamento")).not.toBeInTheDocument();

    financiamento.mockResolvedValueOnce([CAMPANHA] as never);
    await userEvent.click(screen.getByRole("button", { name: "Tentar novamente" }));
    expect(await screen.findByText("2022")).toBeInTheDocument();
  });

  it("falha ao trocar de parlamentar não deixa as campanhas do anterior na tela", async () => {
    financiamento.mockResolvedValueOnce([CAMPANHA] as never);
    const { rerender } = render(<TabFinanciamento politicoId={1} />);
    expect(await screen.findByText("2022")).toBeInTheDocument();

    financiamento.mockRejectedValueOnce(new Error("HTTP 502"));
    rerender(<TabFinanciamento politicoId={2} />);
    expect(await screen.findByText("Não foi possível consultar agora")).toBeInTheDocument();
    expect(screen.queryByText("2022")).not.toBeInTheDocument();
  });
});
