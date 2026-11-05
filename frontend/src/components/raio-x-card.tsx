"use client";

import { useEffect, useState } from "react";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { CircularProgress } from "@/components/circular-progress";
import { SkeletonRaioX } from "@/components/skeleton";
import { fetchPresenca, fetchGastos, fetchEtica } from "@/lib/api";
import { cn } from "@/lib/utils";
import {
  Calendar,
  Wallet,
  Scale,
} from "lucide-react";

// ---------- types ----------

interface PresencaData {
  presenca_percentual?: number;
  sessoes_presentes?: number;
  total_sessoes?: number;
}

interface GastoItem {
  valor: number;
  mes?: number;
  ano?: number;
}

interface EticaItem {
  id: number;
  status: string;
}

interface RaioXCardProps {
  politicoId: number;
  nome: string;
  partido: string | null;
  estado: string | null;
  cargo_atual: string;
  foto_url: string | null;
  compact?: boolean;
}

// ---------- helpers ----------

function formatCurrency(value: number): string {
  if (value >= 1000) {
    return `R$ ${(value / 1000).toFixed(1).replace(".", ",")}mil`;
  }
  return `R$ ${Math.round(value).toLocaleString("pt-BR")}`;
}

function getEticaColor(emAndamento: number): string {
  return emAndamento > 0
    ? "bg-civic-yellow-light text-civic-amber border-civic-amber/30"
    : "bg-muted text-muted-foreground border-border";
}

function getGastosBarWidth(avg: number, max: number): number {
  if (max <= 0) return 0;
  return Math.min(100, (avg / max) * 100);
}

// ---------- component ----------

export function RaioXCard({
  politicoId,
  nome,
  partido,
  estado,
  cargo_atual,
  foto_url,
  compact = false,
}: RaioXCardProps) {
  const [loading, setLoading] = useState(true);
  const [presenca, setPresenca] = useState<PresencaData | null>(null);
  const [gastosMensal, setGastosMensal] = useState<number | null>(null);
  const [eticaCounts, setEticaCounts] = useState<{
    total: number;
    em_andamento: number;
  } | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      setLoading(true);
      try {
        const [pRes, gRes, eRes] = await Promise.allSettled([
          fetchPresenca(politicoId),
          fetchGastos(politicoId),
          fetchEtica(politicoId),
        ]);

        if (cancelled) return;

        // Presenca
        if (pRes.status === "fulfilled" && pRes.value) {
          const data = pRes.value;
          if (typeof data.presenca_percentual === "number") {
            setPresenca(data);
          } else if (Array.isArray(data) && data.length > 0) {
            const total = data.length;
            const presentes = data.filter(
              (s: { presente?: boolean }) => s.presente
            ).length;
            setPresenca({
              presenca_percentual:
                total > 0 ? Math.round((presentes / total) * 100) : 0,
              sessoes_presentes: presentes,
              total_sessoes: total,
            });
          }
        }

        // Gastos — compute monthly average
        if (gRes.status === "fulfilled" && Array.isArray(gRes.value)) {
          const items: GastoItem[] = gRes.value;
          if (items.length > 0) {
            const total = items.reduce((s, g) => s + (g.valor || 0), 0);
            // Estimate distinct months
            const months = new Set(
              items.map((g) => `${g.ano}-${g.mes}`)
            ).size;
            setGastosMensal(months > 0 ? total / months : total);
          } else {
            setGastosMensal(0);
          }
        }

        // Etica
        if (eRes.status === "fulfilled" && Array.isArray(eRes.value)) {
          const items: EticaItem[] = eRes.value;
          setEticaCounts({
            total: items.length,
            em_andamento: items.filter((e) => e.status === "em_andamento")
              .length,
          });
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    load();
    return () => {
      cancelled = true;
    };
  }, [politicoId]);

  if (loading) {
    return <SkeletonRaioX />;
  }

  const initials = nome
    .split(" ")
    .map((w) => w[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();

  const presencaPct = presenca?.presenca_percentual ?? 0;
  const avatarSize = compact ? "w-12 h-12" : "w-20 h-20";
  const GASTOS_REFERENCE = 50000; // reference max for bar width

  return (
    <Card
      className={cn(
        "transition-shadow duration-150 hover:shadow-md",
        compact ? "p-3" : "p-0"
      )}
    >
      <CardContent className={compact ? "p-0" : "p-6 sm:p-8"}>
        <div
          className={cn(
            compact
              ? "flex items-center gap-4"
              : "flex flex-col gap-6"
          )}
        >
          {/* Header: avatar + info */}
          <div className={cn("flex items-center gap-4", compact && "flex-1 min-w-0")}>
            <div
              className={cn(
                "rounded-full ring-2 ring-civic-blue/40 shrink-0",
                avatarSize
              )}
            >
              <Avatar className={cn(avatarSize)}>
                <AvatarImage src={foto_url || undefined} />
                <AvatarFallback className={compact ? "text-xs" : "text-lg"}>
                  {initials}
                </AvatarFallback>
              </Avatar>
            </div>

            <div className="min-w-0">
              <h3
                className={cn(
                  "font-semibold text-civic-blue truncate",
                  compact ? "text-sm" : "text-lg"
                )}
              >
                {nome}
              </h3>
              <div className="flex flex-wrap gap-1.5 mt-1">
                {partido && (
                  <Badge variant="secondary" className="text-xs h-5 px-2">
                    {partido}
                  </Badge>
                )}
                {estado && (
                  <Badge variant="outline" className="text-xs h-5 px-2">
                    {estado}
                  </Badge>
                )}
                <Badge className="text-xs h-5 px-2 bg-primary text-primary-foreground">
                  {cargo_atual.charAt(0).toUpperCase() + cargo_atual.slice(1)}
                </Badge>
              </div>
            </div>
          </div>

          {/* Metrics */}
          <div
            className={cn(
              "grid",
              compact
                ? "gap-4 grid-cols-3 ml-auto shrink-0"
                : "gap-6 grid-cols-3 border-t pt-5"
            )}
          >
            {/* Presenca */}
            <div className="flex flex-col items-center gap-2">
              <CircularProgress
                value={presencaPct}
                size={compact ? 40 : 72}
                strokeWidth={compact ? 3 : 5}
              />
              <span className={cn("text-muted-foreground flex items-center gap-0.5", compact ? "text-xs" : "text-sm")}>
                <Calendar className="h-3 w-3" />
                Presença
              </span>
            </div>

            {/* Gastos */}
            <div className="flex flex-col items-center gap-2">
              <div
                className={cn(
                  "flex flex-col items-center justify-center",
                  compact ? "h-10" : "h-[72px]"
                )}
              >
                <span
                  className={cn(
                    "font-semibold text-civic-blue tabular-nums",
                    compact ? "text-xs" : "text-sm leading-tight text-center"
                  )}
                >
                  {gastosMensal !== null
                    ? `${formatCurrency(gastosMensal)}/mês`
                    : "N/D"}
                </span>
                {gastosMensal !== null && (
                  <div
                    className={cn(
                      "bg-civic-warm-100 rounded-full overflow-hidden mt-1.5",
                      compact ? "w-10 h-1" : "w-20 h-2"
                    )}
                  >
                    <div
                      className="h-full bg-civic-blue rounded-full transition-all duration-200"
                      style={{
                        width: `${getGastosBarWidth(gastosMensal, GASTOS_REFERENCE)}%`,
                      }}
                    />
                  </div>
                )}
              </div>
              <span className={cn("text-muted-foreground flex items-center gap-0.5", compact ? "text-xs" : "text-sm")}>
                <Wallet className="h-3 w-3" />
                Gastos
              </span>
            </div>

            {/* Etica */}
            <div className="flex flex-col items-center gap-2">
              <div
                className={cn(
                  "flex items-center justify-center",
                  compact ? "h-10" : "h-[72px]"
                )}
              >
                {eticaCounts !== null ? (
                  <span
                    className={cn(
                      "inline-flex items-center gap-1 rounded-full border px-3 py-1.5 font-medium text-center",
                      compact ? "text-xs" : "text-sm",
                      getEticaColor(eticaCounts.em_andamento)
                    )}
                  >
                    <Scale className={compact ? "h-3 w-3" : "h-3.5 w-3.5"} />
                    {eticaCounts.total === 0
                      ? "Nenhum processo"
                      : eticaCounts.em_andamento > 0
                        ? `${eticaCounts.em_andamento} em andamento`
                        : `${eticaCounts.total} arquivado${eticaCounts.total > 1 ? "s" : ""}`}
                  </span>
                ) : (
                  <span className="text-xs text-muted-foreground">N/D</span>
                )}
              </div>
              <span className={cn("text-muted-foreground flex items-center gap-0.5", compact ? "text-xs" : "text-sm")}>
                <Scale className="h-3 w-3" />
                Ética
              </span>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
