/**
 * Processos judiciais: só aparecem os que a fonte liga ao parlamentar pelo documento
 * (backend/app/workers/sync_processos.py::classificar_vinculo).
 */

/** Por que a lista pode vir vazia. Usado na ficha, no indicador e no ranking. */
export const EXPLICACAO_VINCULO =
  "Só mostramos processos em que a fonte liga a parte a este parlamentar pelo documento. "
  + "A base pública do DataJud não informa as partes, então um processo com o mesmo nome "
  + "pode ser de outra pessoa e fica de fora.";

/** Rótulo da parte: o papel que a fonte descreve; sem ele, só o polo, em tom neutro. Nunca "Réu" presumido. */
export function rotuloPapel(p: { polo: string | null; papel?: string | null }): string | null {
  const papel = p.papel?.trim();
  if (papel) return papel;
  if (p.polo === "passivo") return "Polo passivo";
  if (p.polo === "ativo") return "Polo ativo";
  return null;
}
