import { ThumbsUp, ThumbsDown, MinusCircle } from "lucide-react";
import type { ParsedVotos } from "@/lib/votacao-utils";

export function VotosBar({ votos }: { votos: ParsedVotos }) {
  const total = votos.total || (votos.sim || 0) + (votos.nao || 0) + (votos.abstencao || 0);
  if (!total) return null;

  const simPct = ((votos.sim || 0) / total) * 100;
  const naoPct = ((votos.nao || 0) / total) * 100;
  const abstPct = ((votos.abstencao || 0) / total) * 100;

  return (
    <div className="space-y-1.5">
      {/* Proportional bar */}
      <div className="flex h-2 rounded-full overflow-hidden bg-muted/30">
        {simPct > 0 && (
          <div
            className="bg-civic-green rounded-l-full transition-all duration-700 ease-out"
            style={{ width: `${simPct}%` }}
          />
        )}
        {abstPct > 0 && (
          <div
            className="bg-gray-400 transition-all duration-700 ease-out"
            style={{ width: `${abstPct}%` }}
          />
        )}
        {naoPct > 0 && (
          <div
            className="bg-civic-red rounded-r-full transition-all duration-700 ease-out"
            style={{ width: `${naoPct}%` }}
          />
        )}
      </div>

      {/* Legend */}
      <div className="flex items-center gap-3 text-xs">
        {votos.sim != null && (
          <span className="inline-flex items-center gap-1 text-civic-green">
            <span className="w-2 h-2 rounded-full bg-civic-green" />
            <span className="font-medium tabular-nums">{votos.sim}</span>
          </span>
        )}
        {votos.abstencao != null && votos.abstencao > 0 && (
          <span className="inline-flex items-center gap-1 text-gray-500">
            <span className="w-2 h-2 rounded-full bg-gray-400" />
            <span className="font-medium tabular-nums">{votos.abstencao}</span>
          </span>
        )}
        {votos.nao != null && (
          <span className="inline-flex items-center gap-1 text-civic-red">
            <span className="w-2 h-2 rounded-full bg-civic-red" />
            <span className="font-medium tabular-nums">{votos.nao}</span>
          </span>
        )}
        {votos.total != null && (
          <span className="text-muted-foreground ml-auto tabular-nums">
            Total: {votos.total}
          </span>
        )}
      </div>
    </div>
  );
}

export function ResultadoBadge({ resultado }: { resultado?: string }) {
  if (!resultado) return null;

  const styles: Record<string, string> = {
    Aprovado: "bg-civic-green-light text-civic-green",
    Mantido: "bg-civic-blue-light text-civic-blue",
    Rejeitado: "bg-civic-red-light text-civic-red",
    Retirado: "bg-muted/50 text-muted-foreground",
  };

  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium transition-colors ${styles[resultado] || "bg-muted/50 text-muted-foreground"}`}
    >
      {resultado}
    </span>
  );
}
