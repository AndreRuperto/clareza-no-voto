"use client";

import { useEffect, useState, useCallback } from "react";
import { DollarSign, UserX, Users } from "lucide-react";
import { Navbar } from "@/components/navbar";
import { Filters } from "@/components/filters";
import { RankingCard } from "@/components/ranking-card";
import { RankingTable } from "@/components/ranking-table";
import { SkeletonCard, SkeletonTable } from "@/components/skeleton";
import { fetchRankingGastos, fetchRankingPresenca } from "@/lib/api";

interface RankingItem {
  id: number;
  nome: string;
  partido: string;
  estado: string;
  total_gastos?: number;
  percentual?: number;
  foto_url?: string;
  [key: string]: unknown;
}

export default function DashboardPage() {
  const [estado, setEstado] = useState("all");
  const [partido, setPartido] = useState("all");
  const [casa, setCasa] = useState("all");
  const [gastosData, setGastosData] = useState<RankingItem[]>([]);
  const [presencaData, setPresencaData] = useState<RankingItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState("gastos");
  const [page, setPage] = useState(1);
  const pageSize = 20;

  const buildParams = useCallback(() => {
    const params = new URLSearchParams();
    if (estado !== "all") params.set("uf", estado);
    if (partido !== "all") params.set("partido", partido);
    if (casa !== "all") params.set("casa", casa);
    params.set("page", String(page));
    params.set("limit", String(pageSize));
    return params.toString();
  }, [estado, partido, casa, page]);

  useEffect(() => {
    setLoading(true);
    const qs = buildParams();
    Promise.all([
      fetchRankingGastos(qs).catch(() => []),
      fetchRankingPresenca(qs).catch(() => []),
    ]).then(([gastos, presenca]) => {
      setGastosData(gastos);
      setPresencaData(presenca);
      setLoading(false);
    });
  }, [buildParams]);

  useEffect(() => {
    setPage(1);
  }, [estado, partido, casa]);

  const topGastador = gastosData.length > 0 ? gastosData[0] : null;
  const maisFaltoso =
    presencaData.length > 0
      ? [...presencaData].sort(
          (a, b) => (a.percentual ?? 100) - (b.percentual ?? 100)
        )[0]
      : null;
  const totalPoliticos = Math.max(gastosData.length, presencaData.length);

  return (
    <>
      <Navbar />
      <main className="max-w-5xl mx-auto py-8 px-4">
        {/* Page header */}
        <div className="animate-fade-in mb-8">
          <h1 className="text-3xl font-bold text-foreground tracking-tight">
            Painel de Transparência
          </h1>
          <p className="text-muted-foreground mt-1">
            Acompanhe gastos, presença e atividade dos parlamentares brasileiros
          </p>
        </div>

        {/* KPI Cards */}
        <section className="animate-fade-in">
          {loading ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 mb-8">
              <SkeletonCard />
              <SkeletonCard />
              <SkeletonCard />
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 mb-8">
              <RankingCard
                icon={DollarSign}
                title="Maior Gastador"
                value={
                  topGastador
                    ? `R$ ${(topGastador.total_gastos ?? 0).toLocaleString("pt-BR", {
                        minimumFractionDigits: 2,
                      })}`
                    : "-"
                }
                subtitle={
                  topGastador
                    ? `${topGastador.nome} (${topGastador.partido})`
                    : "Sem dados"
                }
                color="text-civic-red"
              />
              <RankingCard
                icon={UserX}
                title="Mais Faltoso"
                value={
                  maisFaltoso ? `${maisFaltoso.percentual ?? 0}%` : "-"
                }
                subtitle={
                  maisFaltoso
                    ? `${maisFaltoso.nome} (${maisFaltoso.partido})`
                    : "Sem dados"
                }
                color="text-civic-amber"
              />
              <RankingCard
                icon={Users}
                title="Políticos no Ranking"
                value={String(totalPoliticos)}
                subtitle="Listados com os filtros atuais"
                color="text-civic-blue"
              />
            </div>
          )}
        </section>

        {/* Filters */}
        <section className="animate-fade-in mb-6">
          <Filters
            estado={estado}
            partido={partido}
            casa={casa}
            onEstadoChange={(v) => setEstado(v || "all")}
            onPartidoChange={(v) => setPartido(v || "all")}
            onCasaChange={(v) => setCasa(v || "all")}
          />
        </section>

        {/* Tabs */}
        <section className="animate-fade-in">
          <div className="flex border-b border-border">
            <button
              onClick={() => setTab("gastos")}
              className={`px-5 py-2.5 text-sm font-medium transition-colors relative ${
                tab === "gastos"
                  ? "text-civic-blue"
                  : "text-muted-foreground hover:text-foreground"
              }`}
            >
              Gastos
              {tab === "gastos" && (
                <span className="absolute bottom-0 left-0 right-0 h-0.5 bg-civic-blue rounded-t" />
              )}
            </button>
            <button
              onClick={() => setTab("presenca")}
              className={`px-5 py-2.5 text-sm font-medium transition-colors relative ${
                tab === "presenca"
                  ? "text-civic-blue"
                  : "text-muted-foreground hover:text-foreground"
              }`}
            >
              Presença
              {tab === "presenca" && (
                <span className="absolute bottom-0 left-0 right-0 h-0.5 bg-civic-blue rounded-t" />
              )}
            </button>
          </div>

          <div className="mt-4">
            {loading ? (
              <SkeletonTable />
            ) : tab === "gastos" ? (
              <RankingTable
                data={gastosData}
                valueKey="total_gastos"
                valueLabel="Total Gastos"
                formatValue={(v) =>
                  `R$ ${Number(v).toLocaleString("pt-BR", {
                    minimumFractionDigits: 2,
                  })}`
                }
              />
            ) : (
              <RankingTable
                data={presencaData}
                valueKey="percentual"
                valueLabel="Presença %"
                formatValue={(v) => `${v}%`}
              />
            )}
          </div>
        </section>

        {/* Pagination */}
        <div className="flex items-center justify-center gap-3 mt-8 animate-fade-in">
          <button
            disabled={page <= 1}
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            className="px-4 py-2 text-sm font-medium rounded-lg border border-border text-foreground hover:bg-civic-warm-50 transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
          >
            Anterior
          </button>
          <span className="text-sm text-muted-foreground tabular-nums">
            Página {page}
          </span>
          <button
            disabled={
              (tab === "gastos" && gastosData.length < pageSize) ||
              (tab === "presenca" && presencaData.length < pageSize)
            }
            onClick={() => setPage((p) => p + 1)}
            className="px-4 py-2 text-sm font-medium rounded-lg border border-border text-foreground hover:bg-civic-warm-50 transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
          >
            Próxima
          </button>
        </div>
      </main>
    </>
  );
}
