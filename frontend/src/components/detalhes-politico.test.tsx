import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it, vi } from "vitest";
import { DetalhesPolitico } from "./detalhes-politico";
import { fetchNoticias } from "@/lib/api";

vi.mock("@/lib/api", async (original) => ({
  ...(await original<typeof import("@/lib/api")>()),
  fetchNoticias: vi.fn(),
  fetchPromessas: vi.fn().mockResolvedValue([]),
}));

const noticia = (id: number, titulo: string) => ({ id, titulo, descricao: null, fonte: null, url: "https://exemplo.test", data_publicacao: null });

it("ao trocar de político, a seção aberta não mostra as notícias do anterior enquanto carrega", async () => {
  let responder: (itens: unknown[]) => void = () => {};
  vi.mocked(fetchNoticias).mockImplementation(((id: number) =>
    id === 1 ? Promise.resolve([noticia(1, "Notícia do primeiro")]) : new Promise((ok) => (responder = ok))) as never);

  const { rerender } = render(<DetalhesPolitico politicoId={1} vereador={false} />);
  await userEvent.click(screen.getByRole("button", { name: /Notícias/ }));
  expect(await screen.findByText("Notícia do primeiro")).toBeInTheDocument();

  rerender(<DetalhesPolitico politicoId={2} vereador={false} />);
  expect(screen.queryByText("Notícia do primeiro")).not.toBeInTheDocument();
  expect(screen.getByText("Carregando notícias...")).toBeInTheDocument();

  responder([noticia(2, "Notícia do segundo")]);
  expect(await screen.findByText("Notícia do segundo")).toBeInTheDocument();
});
