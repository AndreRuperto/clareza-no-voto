import { CheckCircle2, XCircle, MinusCircle, AlertCircle } from "lucide-react";

export const VOTO_CONFIG: Record<
  string,
  { label: string; color: string; bgCard: string; icon: typeof CheckCircle2 }
> = {
  sim: { label: "Votou SIM", color: "bg-green-100 text-green-700 border-green-300", bgCard: "border-l-green-500", icon: CheckCircle2 },
  "não": { label: "Votou NÃO", color: "bg-red-100 text-red-700 border-red-300", bgCard: "border-l-red-500", icon: XCircle },
  nao: { label: "Votou NÃO", color: "bg-red-100 text-red-700 border-red-300", bgCard: "border-l-red-500", icon: XCircle },
  abstencao: { label: "Abstenção", color: "bg-gray-100 text-gray-600 border-gray-300", bgCard: "border-l-gray-400", icon: MinusCircle },
  "abstenção": { label: "Abstenção", color: "bg-gray-100 text-gray-600 border-gray-300", bgCard: "border-l-gray-400", icon: MinusCircle },
  ausente: { label: "Ausente", color: "bg-amber-50 text-amber-700 border-amber-300", bgCard: "border-l-amber-400", icon: AlertCircle },
  "obstrução": { label: "Obstrução", color: "bg-purple-100 text-purple-700 border-purple-300", bgCard: "border-l-purple-400", icon: MinusCircle },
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
  const d = new Date(dateStr + "T00:00:00");
  return d.toLocaleDateString("pt-BR", { day: "2-digit", month: "short", year: "numeric" });
}
