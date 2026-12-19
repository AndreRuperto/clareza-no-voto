import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { TabGastos } from "./tab-gastos";
import { fetchGastos } from "@/lib/api";

vi.mock("@/lib/api", () => ({ fetchGastos: vi.fn() }));

const gastos = vi.mocked(fetchGastos);

function pagina(fornecedor: string) {
  return {
    total: 120,
    itens: [{ id: 1, data: "2025-03-01", valor: 10, categoria: "TÁXI", fornecedor }],
    resumo: { quantidade: 120, valor_total: 1200, mediana: 10, meses_com_gasto: 3, por_categoria: [] },
  };
}

beforeEach(() => gastos.mockReset());

describe("TabGastos", () => {
  it("falha ao trocar de página não mostra os itens da página anterior", async () => {
    gastos.mockResolvedValueOnce(pagina("FORNECEDOR DA PÁGINA 1") as never);
    render(<TabGastos politicoId={1} />);
    expect((await screen.findAllByText("FORNECEDOR DA PÁGINA 1")).length).toBeGreaterThan(0);

    gastos.mockRejectedValueOnce(new Error("HTTP 502"));
    await userEvent.click(screen.getByRole("button", { name: /Próxima/ }));
    expect(await screen.findByText("Não foi possível consultar agora")).toBeInTheDocument();
    expect(screen.queryByText("FORNECEDOR DA PÁGINA 1")).not.toBeInTheDocument();

    gastos.mockResolvedValueOnce(pagina("FORNECEDOR DA PÁGINA 2") as never);
    await userEvent.click(screen.getByRole("button", { name: "Tentar novamente" }));
    expect((await screen.findAllByText("FORNECEDOR DA PÁGINA 2")).length).toBeGreaterThan(0);
    expect(gastos).toHaveBeenLastCalledWith(1, 2, 50);
  });
});
