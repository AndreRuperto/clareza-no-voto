import { describe, expect, it } from "vitest";
import { estadoPorNome } from "./estados";

describe("estadoPorNome", () => {
  it("acha a UF pelo nome, sem ligar para acento, caixa ou espaços", () => {
    expect(estadoPorNome("bahia")?.uf).toBe("BA");
    expect(estadoPorNome("SAO PAULO")?.uf).toBe("SP");
    expect(estadoPorNome("  rio   grande do  sul ")?.uf).toBe("RS");
  });

  it("aceita 'Estado da/do/de'", () => {
    expect(estadoPorNome("Estado da Bahia")?.uf).toBe("BA");
    expect(estadoPorNome("estado do Pará")?.uf).toBe("PA");
  });

  it("não confunde nome de pessoa ou pedaço de nome com estado", () => {
    expect(estadoPorNome("Lula")).toBeNull();
    expect(estadoPorNome("Rio")).toBeNull();
    expect(estadoPorNome("")).toBeNull();
  });
});
