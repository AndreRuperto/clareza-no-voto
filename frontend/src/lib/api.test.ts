import { afterEach, describe, expect, it, vi } from "vitest";
import { ErroApi, fetchFeed, fetchPolitico, loginUser } from "./api";

const resposta = (status: number, corpo: unknown) =>
  new Response(JSON.stringify(corpo), { status, headers: { "Content-Type": "application/json" } });

afterEach(() => vi.unstubAllGlobals());

describe("apiFetch", () => {
  it("mostra a mensagem de texto que a API manda", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(resposta(429, { detail: "Muitas tentativas de login. Tente de novo mais tarde." })));
    await expect(loginUser({ email: "a@b.com", senha: "x" })).rejects.toThrow("Muitas tentativas de login");
  });

  it("aceita detail em objeto ({ mensagem })", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(resposta(409, { detail: { mensagem: "Job já rodando" } })));
    await expect(loginUser({ email: "a@b.com", senha: "x" })).rejects.toThrow("Job já rodando");
  });

  it("o erro leva o status HTTP, para a tela separar 404 de falha", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(resposta(404, { detail: "Político não encontrado" })));
    const erro = await fetchPolitico(1).catch((e: unknown) => e);
    expect(erro).toBeInstanceOf(ErroApi);
    expect((erro as ErroApi).status).toBe(404);
  });

  it("com token vencido, renova uma vez e repete o pedido", async () => {
    localStorage.setItem("refresh_token", "r1");
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(resposta(401, { detail: "Token invalido" }))
      .mockResolvedValueOnce(resposta(200, { access_token: "a2", refresh_token: "r2" }))
      .mockResolvedValueOnce(resposta(200, { items: [] }));
    vi.stubGlobal("fetch", fetchMock);

    await expect(fetchFeed("a1")).resolves.toEqual({ items: [] });
    expect(localStorage.getItem("access_token")).toBe("a2");
    const ultimo = fetchMock.mock.calls[2][1] as RequestInit;
    expect((ultimo.headers as Record<string, string>).Authorization).toBe("Bearer a2");
  });
});
