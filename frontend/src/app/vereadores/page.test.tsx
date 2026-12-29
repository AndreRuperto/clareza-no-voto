import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import VereadoresPage from "./page";
import { fetchMunicipios, fetchPoliticos } from "@/lib/api";
import { enderecoAtual, irParaEndereco } from "@/test/navegacao-falsa";

vi.mock("next/navigation", () => import("@/test/navegacao-falsa"));
vi.mock("@/components/navbar", () => ({ Navbar: () => null }));
vi.mock("@/components/footer", () => ({ Footer: () => null }));
vi.mock("@/components/brazil-map", () => ({
  BrazilMap: ({ onSelectUf }: { onSelectUf: (uf: string) => void }) => (
    <button type="button" onClick={() => onSelectUf("SP")}>mapa: SP</button>
  ),
}));
vi.mock("@/lib/api", () => ({
  fetchMunicipios: vi.fn(),
  fetchPoliticos: vi.fn(),
  fetchVereadoresCountByState: vi.fn().mockResolvedValue({ BA: 2, SP: 1 }),
}));

const politicos = vi.mocked(fetchPoliticos);
const vereador = (id: number, nome: string, partido: string, total_bens: number) =>
  ({ id, nome, partido, estado: "BA", municipio: "Salvador", cargo_atual: "vereador", foto_url: null, total_bens });
const nomes = () => screen.queryAllByRole("link").map((a) => a.getAttribute("href"));

beforeEach(() => {
  vi.mocked(fetchMunicipios).mockReset().mockResolvedValue(["Salvador", "Ilhéus"]);
  politicos.mockReset().mockResolvedValue([vereador(1, "Ana", "PT", 10), vereador(2, "Bia", "PL", 90), vereador(3, "Caio", "PT", 50)]);
  window.HTMLElement.prototype.scrollIntoView = vi.fn();
});

describe("Vereadores: escolhas no endereço", () => {
  it("abre um link compartilhado com município, partido e ordem", async () => {
    irParaEndereco("/vereadores?estado=BA&municipio=Salvador&partido=PT&ordem=bens");
    render(<VereadoresPage />);
    await waitFor(() => expect(nomes()).toEqual(["/politico/3", "/politico/1"]));
    expect(politicos.mock.lastCall?.[0]).toContain("estado=BA&municipio=Salvador");
    expect(screen.getByRole("button", { name: "Bens declarados" })).toHaveAttribute("aria-pressed", "true");
  });

  it("filtrar e ordenar muda o endereço", async () => {
    irParaEndereco("/vereadores?estado=BA&municipio=Salvador");
    render(<VereadoresPage />);
    await userEvent.selectOptions(await screen.findByLabelText("Partido"), "PT");
    expect(enderecoAtual()).toBe("/vereadores?estado=BA&municipio=Salvador&partido=PT");
    await userEvent.click(screen.getByRole("button", { name: "Bens declarados" }));
    expect(enderecoAtual()).toBe("/vereadores?estado=BA&municipio=Salvador&partido=PT&ordem=bens");
    expect(nomes()).toEqual(["/politico/3", "/politico/1"]);
  });

  it("trocar o estado tira o município e o partido, que eram do outro", async () => {
    irParaEndereco("/vereadores?estado=BA&municipio=Salvador&partido=PT");
    render(<VereadoresPage />);
    await waitFor(() => expect(nomes()).toHaveLength(2));
    await userEvent.click(screen.getByRole("button", { name: "mapa: SP" }));
    expect(enderecoAtual()).toBe("/vereadores?estado=SP");
    expect(nomes()).toEqual([]);
  });

  it("a lista de um município não aparece sob outro enquanto carrega", async () => {
    irParaEndereco("/vereadores?estado=BA&municipio=Salvador");
    render(<VereadoresPage />);
    await waitFor(() => expect(nomes()).toHaveLength(3));
    politicos.mockReturnValue(new Promise(() => {}) as never);
    act(() => irParaEndereco("/vereadores?estado=BA&municipio=Ilh%C3%A9us"));
    expect(nomes()).toEqual([]);
    expect(screen.getByLabelText("Carregando vereadores")).toBeInTheDocument();
  });
});
