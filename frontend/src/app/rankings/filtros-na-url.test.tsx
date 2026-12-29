import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import RankingsPage from "./page";
import { fetchRankingExtra, fetchRankingGastos } from "@/lib/api";
import { enderecoAtual, irParaEndereco } from "@/test/navegacao-falsa";

vi.mock("next/navigation", () => import("@/test/navegacao-falsa"));
vi.mock("@/components/navbar", () => ({ Navbar: () => null }));
vi.mock("@/components/footer", () => ({ Footer: () => null }));
vi.mock("@/lib/api", () => ({
  fetchRankingGastos: vi.fn(),
  fetchRankingPresenca: vi.fn(),
  fetchRankingExtra: vi.fn(),
  fetchUniversoRankings: vi.fn().mockResolvedValue({ deputado: 0, senador: 0 }),
}));

const gastos = vi.mocked(fetchRankingGastos);
const extra = vi.mocked(fetchRankingExtra);
const pedido = () => Object.fromEntries(new URLSearchParams(gastos.mock.lastCall?.[0]));
const itens = Array.from({ length: 50 }, (_, i) => ({
  id: i + 1, nome: `Parlamentar ${String(i + 1).padStart(2, "0")}`, partido: "PT", estado: "BA", total_gastos: 1000 - i,
}));

beforeEach(() => {
  gastos.mockReset().mockResolvedValue(itens);
  extra.mockReset().mockResolvedValue([]);
});

describe("Rankings: filtros no endereço", () => {
  it("abre um link compartilhado com os filtros, a ordem e a página", async () => {
    irParaEndereco("/rankings?estado=BA&partido=PT&cargo=deputado&nome=par&ordem=nome&pagina=2");
    render(<RankingsPage />);
    expect(await screen.findByText("21–40 de 50")).toBeInTheDocument();
    expect(pedido()).toEqual({ uf: "BA", partido: "PT", cargo: "deputado", nome: "par", limit: "1000" });
    expect(screen.getByLabelText("Nome")).toHaveValue("par");
    expect(screen.getByRole("columnheader", { name: /Parlamentar/ })).toHaveAttribute("aria-sort", "ascending");
    expect(screen.getAllByRole("row")[1]).toHaveTextContent("Parlamentar 21");
  });

  it("mudar a página e a ordem muda o endereço", async () => {
    irParaEndereco("/rankings?estado=BA");
    render(<RankingsPage />);
    await userEvent.click(await screen.findByRole("button", { name: /Próxima/ }));
    expect(enderecoAtual()).toBe("/rankings?estado=BA&pagina=2");
    await userEvent.click(screen.getByRole("button", { name: /Total gasto/ }));
    expect(enderecoAtual()).toBe("/rankings?estado=BA&ordem=menor");
    // A ordem padrão não ocupa o endereço
    await userEvent.click(screen.getByRole("button", { name: /Total gasto/ }));
    expect(enderecoAtual()).toBe("/rankings?estado=BA");
  });

  it("o nome vai para o endereço depois da pausa, e a lista volta para a página 1", async () => {
    irParaEndereco("/rankings?pagina=3");
    render(<RankingsPage />);
    await userEvent.type(screen.getByLabelText("Nome"), "ana ");
    await waitFor(() => expect(enderecoAtual()).toBe("/rankings?nome=ana"));
    expect(screen.getByLabelText("Nome")).toHaveValue("ana ");
    expect(gastos).toHaveBeenCalledTimes(2); // a lista inicial e "ana", não uma por tecla
  });

  it("voltar no navegador devolve o filtro anterior ao campo e à lista", async () => {
    irParaEndereco("/rankings?nome=ana");
    render(<RankingsPage />);
    await screen.findByText("1–20 de 50");
    act(() => irParaEndereco("/rankings?nome=bia"));
    expect(screen.getByLabelText("Nome")).toHaveValue("bia");
    await waitFor(() => expect(pedido().nome).toBe("bia"));
  });

  it("limpar tira todos os filtros de uma vez", async () => {
    irParaEndereco("/rankings?aba=emendas&estado=BA&partido=PT&cargo=deputado&nome=ana&pagina=2");
    render(<RankingsPage />);
    await userEvent.click(screen.getByRole("button", { name: "Limpar filtros" }));
    expect(enderecoAtual()).toBe("/rankings?aba=emendas");
    expect(screen.getByLabelText("Nome")).toHaveValue("");
  });

  it("trocar de ranking mantém os filtros e larga a página e a ordem", async () => {
    irParaEndereco("/rankings?estado=BA&ordem=nome&pagina=2");
    render(<RankingsPage />);
    expect(screen.getByRole("link", { name: "Emendas" })).toHaveAttribute("href", "/rankings?estado=BA&aba=emendas");
  });

  it("valor inválido no endereço é ignorado; página além do fim mostra a última", async () => {
    irParaEndereco("/rankings?estado=XX&cargo=rei&ordem=zzz&pagina=999");
    render(<RankingsPage />);
    expect(await screen.findByText("41–50 de 50")).toBeInTheDocument();
    expect(pedido()).toEqual({ limit: "1000" });
  });
});
