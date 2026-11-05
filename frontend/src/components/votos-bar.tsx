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
            className="bg-civic-sim rounded-l-full transition-all duration-700 ease-out"
            style={{ width: `${simPct}%` }}
          />
        )}
        {abstPct > 0 && (
          <div
            className="bg-muted-foreground transition-all duration-700 ease-out"
            style={{ width: `${abstPct}%` }}
          />
        )}
        {naoPct > 0 && (
          <div
            className="bg-civic-nao rounded-r-full transition-all duration-700 ease-out"
            style={{ width: `${naoPct}%` }}
          />
        )}
      </div>

      {/* Legend */}
      <div className="flex items-center gap-3 text-xs">
        {votos.sim != null && (
          <span className="inline-flex items-center gap-1 text-civic-sim">
            <span className="w-2 h-2 rounded-full bg-civic-sim" />
            <span className="font-medium tabular-nums">{votos.sim}</span>
          </span>
        )}
        {votos.abstencao != null && votos.abstencao > 0 && (
          <span className="inline-flex items-center gap-1 text-muted-foreground">
            <span className="w-2 h-2 rounded-full bg-muted-foreground" />
            <span className="font-medium tabular-nums">{votos.abstencao}</span>
          </span>
        )}
        {votos.nao != null && (
          <span className="inline-flex items-center gap-1 text-civic-nao">
            <span className="w-2 h-2 rounded-full bg-civic-nao" />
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
    Aprovado: "bg-civic-sim-light text-civic-sim",
    Mantido: "bg-primary text-primary-foreground",
    Rejeitado: "bg-civic-nao-light text-civic-nao",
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
