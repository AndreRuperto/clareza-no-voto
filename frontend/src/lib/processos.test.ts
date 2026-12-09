import { describe, expect, it } from "vitest";
import { rotuloPapel } from "./processos";

describe("rotuloPapel", () => {
  it("usa o papel que a fonte descreve", () => {
    expect(rotuloPapel({ polo: "passivo", papel: "Impetrado" })).toBe("Impetrado");
  });
  it("sem papel, mostra só o polo", () => {
    expect(rotuloPapel({ polo: "passivo", papel: null })).toBe("Polo passivo");
    expect(rotuloPapel({ polo: "ativo" })).toBe("Polo ativo");
  });
  it("sem polo nem papel, não mostra selo", () => {
    expect(rotuloPapel({ polo: null, papel: "  " })).toBeNull();
  });
  it("nunca presume réu", () => {
    for (const polo of ["passivo", "ativo", null]) expect(rotuloPapel({ polo }) ?? "").not.toMatch(/réu/i);
  });
});
