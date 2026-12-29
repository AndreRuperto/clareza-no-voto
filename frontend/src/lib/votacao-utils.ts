import { CheckCircle2, XCircle, MinusCircle, AlertCircle, Info } from "lucide-react";

type ConfigVoto = { label: string; color: string; bgCard: string; icon: typeof CheckCircle2 };

/** Registro que não é SIM nem NÃO: visual neutro, para não parecer falta nem posição. */
const neutro = (label: string, icon: typeof CheckCircle2 = Info): ConfigVoto => ({
  label, icon, color: "bg-muted text-muted-foreground border-border", bgCard: "border-l-border",
});

export const VOTO_CONFIG: Record<string, ConfigVoto> = {
  sim: { label: "Votou SIM", color: "bg-azul-doc-claro text-azul-doc border-azul-doc/40", bgCard: "border-l-azul-doc", icon: CheckCircle2 },
  "não": { label: "Votou NÃO", color: "bg-tijolo-claro text-tijolo border-tijolo/40", bgCard: "border-l-tijolo", icon: XCircle },
  nao: { label: "Votou NÃO", color: "bg-tijolo-claro text-tijolo border-tijolo/40", bgCard: "border-l-tijolo", icon: XCircle },
  abstencao: { label: "Abstenção", color: "bg-muted text-muted-foreground border-border", bgCard: "border-l-border", icon: MinusCircle },
  "abstenção": { label: "Abstenção", color: "bg-muted text-muted-foreground border-border", bgCard: "border-l-border", icon: MinusCircle },
  ausente: { label: "Ausente", color: "bg-muted text-muted-foreground border-border", bgCard: "border-l-border", icon: AlertCircle },
  "obstrução": { label: "Obstrução", color: "bg-muted text-muted-foreground border-border", bgCard: "border-l-border", icon: MinusCircle },
  obstrucao: neutro("Obstrução", MinusCircle),
  presente_nao_votou: neutro("Presente, não votou", MinusCircle),
  // Senado. Os três primeiros são traduzidos pelo worker (MIS, AP e LP); os demais chegam com a sigla.
  // Siglas: https://legis.senado.leg.br/dadosabertos/plenario/lista/tiposComparecimento
  ausente_missao: neutro("Em missão oficial"),
  ausente_atividade: neutro("Em atividade parlamentar"),
  licenca: neutro("Licença particular"),
  votou: neutro("Votou (voto secreto)", CheckCircle2),
  ls: neutro("Licença saúde"),
  lsp: neutro("Licença saúde e particular"),
  lpa: neutro("Licença particular"),
  lap: neutro("Licença paternidade ou adotante"),
  lg: neutro("Licença gestante"),
  la: neutro("Licença adotante"),
  laf: neutro("Licença por doença na família"),
  lga: neutro("Licença casamento"),
  ln: neutro("Licença por luto"),
  lcs: neutro("Licença com suplente convocado"),
  leg: neutro("Licença eleições gerais"),
  il: neutro("Licença interrompida"),
  l1: neutro("Missão política ou cultural"),
  l2: neutro("Licença saúde"),
  l3: neutro("Licença particular"),
  l4: neutro("Representando o Senado"),
  l5: neutro("Candidatura à Presidência ou Vice"),
  lc: neutro("Candidatura à Presidência ou Vice"),
  l6: neutro("Em solenidade oficial"),
  rep: neutro("Representando o Senado em solenidade"),
  // NA e L7 são "Dispositivo não citado": o Senado não diz o motivo
  na: neutro("Não votou, motivo não informado", AlertCircle),
  l7: neutro("Não votou, motivo não informado", AlertCircle),
  nr: neutro("Não registrou voto", MinusCircle),
  ob: neutro("Obstrução", MinusCircle),
  "p-od": neutro("Presente, em obstrução", MinusCircle),
  aus: neutro("Ausência comunicada", AlertCircle),
  pr: neutro("Presidiu a votação"),
  ps: neutro("Presidiu a sessão"),
  sf: neutro("Presente no Senado"),
  psf: neutro("Presente no Senado"),
  mer: neutro("No Parlamento do Mercosul"),
  vo: neutro("Votou", CheckCircle2),
  vs: neutro("Votação secreta"),
  si: neutro("Votação simbólica"),
  nh: neutro("Não houve votação"),
  rr: neutro("Requerimento de retirada"),
  gr: neutro("Grupo de risco"),
  ep: neutro("Exercendo a Presidência da República"),
  epr: neutro("Exercendo a Presidência da República"),
  afo: neutro("Afastado do exercício"),
  dj: neutro("Afastado por decisão judicial"),
  ll: neutro("Privado de liberdade"),
  ter: neutro("Mandato encerrado"),
  ren: neutro("Renunciou ao mandato"),
  per: neutro("Perdeu o mandato"),
  cas: neutro("Mandato cassado pela Justiça Eleitoral"),
  imp: neutro("Mandato impugnado"),
  ret: neutro("Retorno do titular"),
  dis: neutro("Câmara dissolvida"),
  fal: neutro("Falecimento"),
  // Câmara: o art. 17 do Regimento é o de quem preside, que em regra não vota
  "artigo 17": neutro("Presidiu a sessão"),
};

/** Rótulo de um voto gravado. Código novo vira "Outro registro", nunca aparece cru. */
export function configDoVoto(voto: string | null | undefined): ConfigVoto | null {
  const chave = voto?.trim().toLowerCase();
  if (!chave) return null;
  // O Senado grava "Presidente (art. 51 RISF)", cortado em 20 letras
  if (chave.startsWith("presidente")) return neutro("Presidiu a sessão");
  return Object.hasOwn(VOTO_CONFIG, chave) ? VOTO_CONFIG[chave] : neutro("Outro registro");
}

/** Título do cartão: no Senado o resumo repete o texto da votação, que já aparece em "Em votação". */
export function tituloDaVotacao(resumo: string | null | undefined, emVotacao: string | null | undefined) {
  if (!resumo) return null;
  if (emVotacao && resumo.endsWith(`: ${emVotacao}`)) return resumo.slice(0, -(emVotacao.length + 2));
  return resumo === emVotacao ? null : resumo;
}

export interface ParsedVotos {
  sim?: number;
  nao?: number;
  abstencao?: number;
  total?: number;
  resultado?: string;
}

export function parseDescricao(descricao: string): { titulo: string; votos: ParsedVotos } {
  const votos: ParsedVotos = {};

  const simMatch = descricao.match(/Sim[:\s]+(\d+)/i);
  const naoMatch = descricao.match(/N[aã]o[:\s]+(\d+)/i);
  const abstMatch = descricao.match(/Absten[çc][aã]o[:\s]*(\d+)/i);
  const totalMatch = descricao.match(/Total[:\s]+(\d+)/i);

  if (simMatch) votos.sim = parseInt(simMatch[1]);
  if (naoMatch) votos.nao = parseInt(naoMatch[1]);
  if (abstMatch) votos.abstencao = parseInt(abstMatch[1]);
  if (totalMatch) votos.total = parseInt(totalMatch[1]);

  const resultadoPatterns = [
    /^(Mantido[^.]*)\./i,
    /^(Rejeitado[^.]*)\./i,
    /^(Aprovado[^.]*)\./i,
    /^(Retirado[^.]*)\./i,
  ];

  let titulo = descricao;
  for (const pattern of resultadoPatterns) {
    const match = descricao.match(pattern);
    if (match) {
      titulo = match[1];
      votos.resultado = titulo.toLowerCase().includes("rejeitado") ? "Rejeitado"
        : titulo.toLowerCase().includes("mantido") ? "Mantido"
        : titulo.toLowerCase().includes("aprovado") ? "Aprovado"
        : titulo.toLowerCase().includes("retirado") ? "Retirado"
        : undefined;
      break;
    }
  }

  if (titulo === descricao) {
    const cutIdx = descricao.search(/\s*(Sim[:\s]|Resultado[:\s])/i);
    if (cutIdx > 10) {
      titulo = descricao.substring(0, cutIdx).replace(/[.\s]+$/, "");
    }
  }

  return { titulo, votos };
}

export function formatDate(dateStr: string) {
  const [year, month, day] = dateStr.split("-");
  return `${day}/${month}/${year}`;
}
