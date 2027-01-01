/** Nome do cargo para exibir ("deputado" → "Deputado federal"). */
export const CARGO: Record<string, string> = {
  deputado: "Deputado federal",
  senador: "Senador",
  deputado_estadual: "Deputado estadual",
  deputado_distrital: "Deputado distrital",
  vereador: "Vereador",
  prefeito: "Prefeito",
  governador: "Governador",
  // Inclui licenciados (com suplente no lugar) e quem já encerrou o mandato
  "ex-senador": "Senador fora do exercício",
  "ex-deputado": "Ex-deputado federal",
  "ex-governador": "Ex-governador",
  "ex-deputado-estadual": "Ex-deputado estadual",
  "ex-deputado-distrital": "Ex-deputado distrital",
};

export function nomeCargo(cargo: string | null | undefined): string {
  if (!cargo) return "";
  return CARGO[cargo] ?? cargo.charAt(0).toUpperCase() + cargo.slice(1);
}
