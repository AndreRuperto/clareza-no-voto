/** Datas das legislaturas do Congresso, como em backend/app/services/legislatura.py (ADR 011). */
const NUMERO_BASE = 57;
const ANO_BASE = 2023;
const DURACAO_ANOS = 4;

/** Primeiro ano com dados no site. */
export const PRIMEIRO_ANO = ANO_BASE;

/** Número da legislatura em curso. Ela muda em 1º de fevereiro: janeiro ainda é da anterior. */
export function legislaturaEm(dia: Date): number {
  const ano = dia.getFullYear() - (dia.getMonth() === 0 ? 1 : 0);
  return NUMERO_BASE + Math.floor((ano - ANO_BASE) / DURACAO_ANOS);
}

/** 57 → "Mandato 2023 a 2026": os anos de trabalho, sem o janeiro final. */
export function rotuloMandato(numero: number): string {
  const inicio = ANO_BASE + (numero - NUMERO_BASE) * DURACAO_ANOS;
  return `Mandato ${inicio} a ${inicio + DURACAO_ANOS - 1}`;
}

/** Legislaturas com dados no site, da mais recente para a mais antiga. */
export function legislaturasComDados(hoje: Date): number[] {
  const atual = legislaturaEm(hoje);
  return Array.from({ length: atual - NUMERO_BASE + 1 }, (_, i) => atual - i);
}
