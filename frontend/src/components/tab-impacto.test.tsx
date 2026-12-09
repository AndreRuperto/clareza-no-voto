import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { TabImpacto } from "./tab-impacto";
import { fetchEmendas, fetchIndicadores, fetchRedesSociais } from "@/lib/api";

vi.mock("@/lib/api", () => ({ fetchIndicadores: vi.fn(), fetchRedesSociais: vi.fn(), fetchEmendas: vi.fn() }));

const indicadores = vi.mocked(fetchIndicadores);
const redes = vi.mocked(fetchRedesSociais);
const emendas = vi.mocked(fetchEmendas);
const falha = () => Promise.reject(new Error("HTTP 502"));

beforeEach(() => {
  indicadores.mockReset();
  redes.mockReset();
  emendas.mockReset();
});

describe("TabImpacto: falha não vira 'nenhum indicador'", () => {
  it("todas as fontes vazias: diz que não há indicador", async () => {
    for (const f of [indicadores, redes, emendas]) f.mockResolvedValueOnce([] as never);
    render(<TabImpacto politicoId={1} />);
    expect(await screen.findByText("Nenhum indicador disponível")).toBeInTheDocument();
  });

  it("todas as fontes falham: falha total com tentar de novo", async () => {
    for (const f of [indicadores, redes, emendas]) f.mockReturnValueOnce(falha() as never);
    render(<TabImpacto politicoId={1} />);
    expect(await screen.findByText("Não foi possível consultar agora")).toBeInTheDocument();
    expect(screen.queryByText("Nenhum indicador disponível")).not.toBeInTheDocument();
  });

  it("só emendas falham: avisa a fonte pendente e tenta de novo só uma vez por clique", async () => {
    indicadores.mockResolvedValue([] as never);
    redes.mockResolvedValue([] as never);
    emendas.mockReturnValueOnce(falha() as never).mockResolvedValueOnce([] as never);
    render(<TabImpacto politicoId={1} />);

    expect(await screen.findByText(/Não foi possível consultar emendas agora/)).toBeInTheDocument();
    expect(screen.queryByText("Nenhum indicador disponível")).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Tentar novamente" }));
    expect(await screen.findByText("Nenhum indicador disponível")).toBeInTheDocument();
    expect(emendas).toHaveBeenCalledTimes(2);
  });
});
