import { ThumbsUp, ThumbsDown, MinusCircle } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import type { ParsedVotos } from "@/lib/votacao-utils";

export function VotosBar({ votos }: { votos: ParsedVotos }) {
  const total = votos.total || (votos.sim || 0) + (votos.nao || 0) + (votos.abstencao || 0);
  if (!total) return null;

  const simPct = ((votos.sim || 0) / total) * 100;
  const naoPct = ((votos.nao || 0) / total) * 100;
  const abstPct = ((votos.abstencao || 0) / total) * 100;

  return (
    <div className="space-y-1.5">
      <div className="flex h-2.5 rounded-full overflow-hidden bg-gray-100">
        {simPct > 0 && (
          <div className="bg-green-500 transition-all" style={{ width: `${simPct}%` }} />
        )}
        {abstPct > 0 && (
          <div className="bg-gray-400 transition-all" style={{ width: `${abstPct}%` }} />
        )}
        {naoPct > 0 && (
          <div className="bg-red-500 transition-all" style={{ width: `${naoPct}%` }} />
        )}
      </div>

      <div className="flex items-center gap-4 text-xs">
        {votos.sim != null && (
          <div className="flex items-center gap-1">
            <ThumbsUp className="w-3 h-3 text-green-600" />
            <span className="text-green-700 font-medium">{votos.sim}</span>
          </div>
        )}
        {votos.abstencao != null && votos.abstencao > 0 && (
          <div className="flex items-center gap-1">
            <MinusCircle className="w-3 h-3 text-gray-400" />
            <span className="text-gray-500 font-medium">{votos.abstencao}</span>
          </div>
        )}
        {votos.nao != null && (
          <div className="flex items-center gap-1">
            <ThumbsDown className="w-3 h-3 text-red-600" />
            <span className="text-red-700 font-medium">{votos.nao}</span>
          </div>
        )}
        {votos.total != null && (
          <span className="text-gray-400 ml-auto">Total: {votos.total}</span>
        )}
      </div>
    </div>
  );
}

export function ResultadoBadge({ resultado }: { resultado?: string }) {
  if (!resultado) return null;

  const styles: Record<string, string> = {
    Aprovado: "bg-green-50 text-green-700 border-green-200",
    Mantido: "bg-blue-50 text-blue-700 border-blue-200",
    Rejeitado: "bg-red-50 text-red-700 border-red-200",
    Retirado: "bg-gray-50 text-gray-600 border-gray-200",
  };

  return (
    <Badge variant="outline" className={`text-xs font-medium ${styles[resultado] || ""}`}>
      {resultado}
    </Badge>
  );
}
