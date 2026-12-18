import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { RankingTable, type RankingItem } from "./ranking-table";

function itens(n: number, uf = "SP"): RankingItem[] {
  return Array.from({ length: n }, (_, i) => ({ id: i + 1, nome: `Parlamentar ${i + 1}`, partido: "X", estado: uf, total: n - i }));
}

describe("RankingTable", () => {
  it("ao filtrar estando numa página avançada, mostra as linhas do novo resultado", async () => {
    const { rerender } = render(<RankingTable data={itens(100)} valueKey="total" valueLabel="Total" />);
    for (let i = 0; i < 4; i++) await userEvent.click(screen.getByRole("button", { name: /Próxima/ }));
    expect(screen.getByText("81–100 de 100")).toBeInTheDocument();

    rerender(<RankingTable data={itens(15, "AC")} valueKey="total" valueLabel="Total" />);
    // linhas da tabela, sem o cabeçalho
    expect(screen.getAllByRole("row")).toHaveLength(15 + 1);
    expect(screen.getByText("Parlamentar 1")).toBeInTheDocument();
  });
});
