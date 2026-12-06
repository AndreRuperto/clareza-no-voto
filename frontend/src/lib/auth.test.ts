import { describe, expect, it } from "vitest";
import { clearTokens, getStoredToken, parseJwt, storeTokens } from "./auth";

const jwt = (payload: object) => `x.${btoa(JSON.stringify(payload)).replace(/=+$/, "")}.y`;

describe("parseJwt", () => {
  it("lê o id do usuário do token", () => {
    expect(parseJwt(jwt({ sub: "42" }))).toEqual({ id: 42, email: "", nome: null });
  });

  it("token quebrado não derruba a página", () => {
    expect(parseJwt("lixo")).toBeNull();
  });
});

describe("tokens no localStorage", () => {
  it("guarda e apaga os dois tokens", () => {
    storeTokens("a", "r");
    expect(getStoredToken()).toBe("a");
    clearTokens();
    expect(getStoredToken()).toBeNull();
    expect(localStorage.getItem("refresh_token")).toBeNull();
  });
});
