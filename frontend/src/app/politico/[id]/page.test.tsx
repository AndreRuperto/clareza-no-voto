import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import PoliticoPage from "./page";
import { ErroApi, fetchPolitico } from "@/lib/api";

vi.mock("next/navigation", () => ({ useParams: () => ({ id: "7" }) }));
vi.mock("@/components/navbar", () => ({ Navbar: () => null }));
vi.mock("@/components/footer", () => ({ Footer: () => null }));
vi.mock("@/components/perfil-header", () => ({ PerfilHeader: ({ politico }: { politico: { nome: string } }) => <h1>{politico.nome}</h1> }));
vi.mock("@/components/indicadores-mandato", () => ({ IndicadoresMandato: () => null }));
vi.mock("@/components/detalhes-politico", () => ({ DetalhesPolitico: () => null }));
vi.mock("@/lib/api", async (original) => ({
  ...(await original<typeof import("@/lib/api")>()),
  fetchPolitico: vi.fn(),
}));

const buscar = vi.mocked(fetchPolitico);
beforeEach(() => buscar.mockReset());

it("404: a ficha não existe", async () => {
  buscar.mockRejectedValueOnce(new ErroApi("Político não encontrado", 404));
  render(<PoliticoPage />);
  expect(await screen.findByText("Não achamos este parlamentar")).toBeInTheDocument();
});

it.each([
  ["erro 500", new ErroApi("Erro na requisicao", 500)],
  ["sem conexão", new TypeError("Failed to fetch")],
])("%s: diz que a consulta falhou e abre a ficha ao tentar de novo", async (_, erro) => {
  buscar.mockRejectedValueOnce(erro).mockResolvedValueOnce({ id: 7, nome: "Fulana de Teste", cargo_atual: "deputado" } as never);
  render(<PoliticoPage />);
  expect(await screen.findByText("Não foi possível abrir esta ficha agora")).toBeInTheDocument();
  expect(screen.queryByText("Não achamos este parlamentar")).not.toBeInTheDocument();

  await userEvent.click(screen.getByRole("button", { name: "Tentar novamente" }));
  expect(await screen.findByText("Fulana de Teste")).toBeInTheDocument();
});
