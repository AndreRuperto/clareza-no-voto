import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import FeedPage from "./page";
import { AuthContext, type AuthContextType } from "@/lib/auth";
import { fetchFeed } from "@/lib/api";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));
vi.mock("@/components/navbar", () => ({ Navbar: () => null }));
vi.mock("@/components/footer", () => ({ Footer: () => null }));
vi.mock("@/lib/api", () => ({ fetchFeed: vi.fn() }));

const feed = vi.mocked(fetchFeed);

const LOGADO: AuthContextType = {
  user: { id: 1, email: "", nome: null }, token: "t", login: () => {}, logout: () => {},
  isAuthenticated: true, pronto: true,
};

function renderizar() {
  return render(
    <AuthContext.Provider value={LOGADO}>
      <FeedPage />
    </AuthContext.Provider>,
  );
}

beforeEach(() => feed.mockReset());

describe("FeedPage", () => {
  it("falha da API não vira 'você não acompanha ninguém' e permite tentar de novo", async () => {
    feed.mockRejectedValueOnce(new Error("HTTP 500"));
    renderizar();
    expect(await screen.findByText("Não foi possível consultar agora")).toBeInTheDocument();
    expect(screen.queryByText("Você ainda não acompanha ninguém")).not.toBeInTheDocument();

    feed.mockResolvedValueOnce([] as never);
    await userEvent.click(screen.getByRole("button", { name: "Tentar novamente" }));
    expect(await screen.findByText("Você ainda não acompanha ninguém")).toBeInTheDocument();
    expect(feed).toHaveBeenCalledTimes(2);
  });

  it("lista vazia de verdade continua dizendo que não acompanha ninguém", async () => {
    feed.mockResolvedValueOnce([] as never);
    renderizar();
    expect(await screen.findByText("Você ainda não acompanha ninguém")).toBeInTheDocument();
  });
});
