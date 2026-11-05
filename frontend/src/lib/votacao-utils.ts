import { CheckCircle2, XCircle, MinusCircle, AlertCircle } from "lucide-react";

export const VOTO_CONFIG: Record<
  string,
  { label: string; color: string; bgCard: string; icon: typeof CheckCircle2 }
> = {
  sim: { label: "Votou SIM", color: "bg-civic-sim-light text-civic-sim border-civic-sim/40", bgCard: "border-l-civic-sim", icon: CheckCircle2 },
  "não": { label: "Votou NÃO", color: "bg-civic-nao-light text-civic-nao border-civic-nao/40", bgCard: "border-l-civic-nao", icon: XCircle },
  nao: { label: "Votou NÃO", color: "bg-civic-nao-light text-civic-nao border-civic-nao/40", bgCard: "border-l-civic-nao", icon: XCircle },
  abstencao: { label: "Abstenção", color: "bg-muted text-muted-foreground border-border", bgCard: "border-l-border", icon: MinusCircle },
  "abstenção": { label: "Abstenção", color: "bg-muted text-muted-foreground border-border", bgCard: "border-l-border", icon: MinusCircle },
  ausente: { label: "Ausente", color: "bg-muted text-muted-foreground border-border", bgCard: "border-l-border", icon: AlertCircle },
  "obstrução": { label: "Obstrução", color: "bg-muted text-muted-foreground border-border", bgCard: "border-l-border", icon: MinusCircle },
};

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
