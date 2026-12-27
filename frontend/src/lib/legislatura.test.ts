import { describe, expect, it } from "vitest";
import { legislaturaEm, legislaturasComDados, rotuloMandato } from "./legislatura";

describe("legislatura", () => {
  it("muda em 1º de fevereiro, não em janeiro", () => {
    expect(legislaturaEm(new Date(2026, 11, 27))).toBe(57);
    expect(legislaturaEm(new Date(2027, 0, 31))).toBe(57);
    expect(legislaturaEm(new Date(2027, 1, 1))).toBe(58);
    expect(legislaturaEm(new Date(2031, 0, 31))).toBe(58);
  });

  it("lista só as que têm dados, da mais recente para a mais antiga", () => {
    expect(legislaturasComDados(new Date(2027, 0, 31))).toEqual([57]);
    expect(legislaturasComDados(new Date(2027, 1, 1))).toEqual([58, 57]);
  });

  it("dá nome ao mandato pelos anos", () => {
    expect(rotuloMandato(57)).toBe("Mandato 2023 a 2026");
    expect(rotuloMandato(58)).toBe("Mandato 2027 a 2030");
  });
});
