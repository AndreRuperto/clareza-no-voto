import { describe, expect, it } from "vitest";
import { nomeCargo } from "./cargos";

describe("nomeCargo", () => {
  it("traduz os cargos conhecidos", () => {
    expect(nomeCargo("deputado")).toBe("Deputado federal");
    expect(nomeCargo("ex-senador")).toBe("Senador fora do exercício");
    expect(nomeCargo("ex-governador")).toBe("Ex-governador");
    expect(nomeCargo("ex-deputado-estadual")).toBe("Ex-deputado estadual");
    expect(nomeCargo("ex-deputado-distrital")).toBe("Ex-deputado distrital");
  });

  it("capitaliza um cargo novo em vez de sumir com ele", () => {
    expect(nomeCargo("suplente")).toBe("Suplente");
  });

  it("devolve vazio sem cargo", () => {
    expect(nomeCargo(null)).toBe("");
    expect(nomeCargo(undefined)).toBe("");
  });
});
