import { render } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import AuthenticatedLayout from "./layout";
import { AuthContext, type AuthContextType } from "@/lib/auth";

const push = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ push }) }));
vi.mock("@/components/navbar", () => ({ Navbar: () => null }));

function contexto(parcial: Partial<AuthContextType>): AuthContextType {
  return { user: null, token: null, login: () => {}, logout: () => {}, isAuthenticated: false, pronto: false, ...parcial };
}

function renderizar(valor: AuthContextType) {
  return render(
    <AuthContext.Provider value={valor}>
      <AuthenticatedLayout>conteúdo</AuthenticatedLayout>
    </AuthContext.Provider>,
  );
}

beforeEach(() => push.mockReset());

describe("AuthenticatedLayout", () => {
  it("não manda para o login antes de ler a sessão salva", () => {
    renderizar(contexto({ pronto: false }));
    expect(push).not.toHaveBeenCalled();
  });

  it("depois de ler a sessão, sem login, manda para o login", () => {
    renderizar(contexto({ pronto: true }));
    expect(push).toHaveBeenCalledWith("/login");
  });

  it("com login, mostra o conteúdo", () => {
    const { container } = renderizar(contexto({ pronto: true, isAuthenticated: true, token: "t" }));
    expect(push).not.toHaveBeenCalled();
    expect(container.textContent).toContain("conteúdo");
  });
});
