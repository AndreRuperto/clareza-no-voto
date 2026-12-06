import { describe, expect, it } from "vitest";
import { nomeCargo } from "./cargos";

describe("nomeCargo", () => {
  it("traduz os cargos conhecidos", () => {
    expect(nomeCargo("deputado")).toBe("Deputado federal");
    expect(nomeCargo("ex-senador")).toBe("Senador fora do exercício");
  });

  it("capitaliza um cargo novo em vez de sumir com ele", () => {
    expect(nomeCargo("suplente")).toBe("Suplente");
  });

  it("devolve vazio sem cargo", () => {
    expect(nomeCargo(null)).toBe("");
    expect(nomeCargo(undefined)).toBe("");
  });
});
