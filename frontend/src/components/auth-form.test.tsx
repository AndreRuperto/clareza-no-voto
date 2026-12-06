import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { AuthForm } from "./auth-form";

vi.mock("next/link", () => ({
  default: ({ children, href, ...props }: { children: React.ReactNode; href: string }) => (
    <a href={href} {...props}>{children}</a>
  ),
}));

describe("AuthForm", () => {
  it("envia e-mail e senha no login", async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined);
    render(<AuthForm title="Entrar" submitLabel="Entrar" onSubmit={onSubmit} />);

    await userEvent.type(screen.getByLabelText("Email"), "ana@exemplo.com");
    await userEvent.type(screen.getByLabelText("Senha"), "segredo123");
    await userEvent.click(screen.getByRole("button", { name: "Entrar" }));

    expect(onSubmit).toHaveBeenCalledWith({ email: "ana@exemplo.com", senha: "segredo123" });
  });

  it("mostra o erro da API num alerta e libera o botão de novo", async () => {
    const onSubmit = vi.fn().mockRejectedValue(new Error("Muitas tentativas de login. Tente de novo mais tarde."));
    render(<AuthForm title="Entrar" submitLabel="Entrar" onSubmit={onSubmit} />);

    await userEvent.type(screen.getByLabelText("Email"), "ana@exemplo.com");
    await userEvent.type(screen.getByLabelText("Senha"), "errada123");
    await userEvent.click(screen.getByRole("button", { name: "Entrar" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Muitas tentativas de login");
    expect(screen.getByRole("button", { name: "Entrar" })).toBeEnabled();
  });

  it("no cadastro, senhas diferentes param antes de chamar a API", async () => {
    const onSubmit = vi.fn();
    render(<AuthForm title="Criar conta" submitLabel="Criar conta" onSubmit={onSubmit} showNome showConfirmSenha />);

    await userEvent.type(screen.getByLabelText("Nome"), "Ana");
    await userEvent.type(screen.getByLabelText("Email"), "ana@exemplo.com");
    await userEvent.type(screen.getByLabelText("Senha"), "segredo123");
    await userEvent.type(screen.getByLabelText("Confirmar senha"), "segredo124");
    await userEvent.click(screen.getByRole("button", { name: "Criar conta" }));

    expect(screen.getByRole("alert")).toHaveTextContent("As senhas não coincidem.");
    expect(onSubmit).not.toHaveBeenCalled();
  });

  it("pede pelo menos 8 caracteres no cadastro, como a API, e não trava o login de senhas antigas", () => {
    const { unmount } = render(<AuthForm title="Criar conta" submitLabel="Criar conta" onSubmit={vi.fn()} showConfirmSenha />);
    expect(screen.getByLabelText("Senha")).toHaveAttribute("minLength", "8");
    unmount();
    render(<AuthForm title="Entrar" submitLabel="Entrar" onSubmit={vi.fn()} />);
    expect(screen.getByLabelText("Senha")).not.toHaveAttribute("minLength");
  });

  it("o botão do olho mostra e esconde a senha", async () => {
    render(<AuthForm title="Entrar" submitLabel="Entrar" onSubmit={vi.fn()} />);
    const senha = screen.getByLabelText("Senha");
    expect(senha).toHaveAttribute("type", "password");
    await userEvent.click(screen.getByRole("button", { name: "Mostrar senha" }));
    expect(senha).toHaveAttribute("type", "text");
  });
});
