import { CheckCircle2, XCircle, MinusCircle, AlertCircle } from "lucide-react";

export const VOTO_CONFIG: Record<
  string,
  { label: string; color: string; bgCard: string; icon: typeof CheckCircle2 }
> = {
  sim: { label: "Votou SIM", color: "bg-azul-doc-claro text-azul-doc border-azul-doc/40", bgCard: "border-l-azul-doc", icon: CheckCircle2 },
  "não": { label: "Votou NÃO", color: "bg-tijolo-claro text-tijolo border-tijolo/40", bgCard: "border-l-tijolo", icon: XCircle },
  nao: { label: "Votou NÃO", color: "bg-tijolo-claro text-tijolo border-tijolo/40", bgCard: "border-l-tijolo", icon: XCircle },
  abstencao: { label: "Abstenção", color: "bg-muted text-muted-foreground border-border", bgCard: "border-l-border", icon: MinusCircle },
  "abstenção": { label: "Abstenção", color: "bg-muted text-muted-foreground border-border", bgCard: "border-l-border", icon: MinusCircle },
  ausente: { label: "Ausente", color: "bg-muted text-muted-foreground border-border", bgCard: "border-l-border", icon: AlertCircle },
  "obstrução": { label: "Obstrução", color: "bg-muted text-muted-foreground border-border", bgCard: "border-l-border", icon: MinusCircle },
};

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
