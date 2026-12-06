import { describe, expect, it } from "vitest";
import { formatDate, parseDescricao } from "./votacao-utils";

describe("parseDescricao", () => {
  it("separa o resultado e os votos", () => {
    const { titulo, votos } = parseDescricao("Aprovado o Requerimento. Sim: 300; Não: 120; Abstenção: 2; Total: 422");
    expect(titulo).toBe("Aprovado o Requerimento");
    expect(votos).toEqual({ sim: 300, nao: 120, abstencao: 2, total: 422, resultado: "Aprovado" });
  });

  it("sem resultado no começo, corta o título antes dos votos", () => {
    const { titulo, votos } = parseDescricao("Votação da emenda número 3. Sim: 10 Não: 5");
    expect(titulo).toBe("Votação da emenda número 3");
    expect(votos.resultado).toBeUndefined();
  });

  it("texto sem votos fica como veio", () => {
    expect(parseDescricao("Sessão deliberativa").titulo).toBe("Sessão deliberativa");
  });
});

describe("formatDate", () => {
  it("vira dd/mm/aaaa sem passar por Date (sem erro de fuso)", () => {
    expect(formatDate("2025-01-01")).toBe("01/01/2025");
  });
});
