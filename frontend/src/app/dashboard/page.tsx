"use client";

import { useEffect, useState, useCallback } from "react";
import { DollarSign, UserX } from "lucide-react";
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
  const [cargo, setCargo] = useState("all");
  const [nome, setNome] = useState("");
  const [gastosData, setGastosData] = useState<RankingItem[]>([]);
  const [presencaData, setPresencaData] = useState<RankingItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState("gastos");

  const buildParams = useCallback(() => {
    const params = new URLSearchParams();
    if (estado !== "all") params.set("uf", estado);
    if (partido !== "all") params.set("partido", partido);
    if (casa !== "all") params.set("casa", casa);
    if (cargo !== "all") params.set("cargo", cargo);
    if (nome.trim()) params.set("nome", nome.trim());
    params.set("limit", "1000");
    return params.toString();
  }, [estado, partido, casa, cargo, nome]);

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
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-8">
              <SkeletonCard />
              <SkeletonCard />
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-8">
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
            </div>
          )}
        </section>

        {/* Filters */}
        <section className="animate-fade-in mb-6">
          {!loading && totalPoliticos > 0 && (
            <p className="text-sm text-muted-foreground mb-3">
              <span className="font-semibold text-foreground tabular-nums">{totalPoliticos}</span> políticos encontrados
            </p>
          )}
          <Filters
            estado={estado}
            partido={partido}
            casa={casa}
            cargo={cargo}
            nome={nome}
            onEstadoChange={(v) => setEstado(v || "all")}
            onPartidoChange={(v) => setPartido(v || "all")}
            onCasaChange={(v) => setCasa(v || "all")}
            onCargoChange={(v) => setCargo(v || "all")}
            onNomeChange={setNome}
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
              <>
              <p className="mb-3 text-sm text-muted-foreground">
                Soma da cota parlamentar registrada desde 2023. Senadores e deputados têm cotas diferentes,
                que também variam por estado.
              </p>
              <RankingTable
                data={gastosData}
                valueKey="total_gastos"
                valueLabel="Total gasto"
                barLabel="Comparado ao maior gasto da lista"
                formatValue={(v) =>
                  `R$ ${Number(v).toLocaleString("pt-BR", {
                    minimumFractionDigits: 2,
                    maximumFractionDigits: 2,
                  })}`
                }
              />
              </>
            ) : (
              <RankingTable
                data={presencaData}
                valueKey="percentual"
                valueLabel="Presença"
                barLabel="Sessões com presença"
                maxValue={100}
                formatValue={(v) => `${Number(v).toLocaleString("pt-BR", { maximumFractionDigits: 1 })}%`}
                formatDetail={(item) => {
                  const total = Number(item.total_sessoes) || 0;
                  if (!total) return null;
                  const presentes = Number(item.presencas) || 0;
                  const justificadas = Number(item.faltas_justificadas) || 0;
                  const sessoes = `${presentes.toLocaleString("pt-BR")} de ${total.toLocaleString("pt-BR")} sessões`;
                  return justificadas
                    ? `${sessoes}\n${justificadas} ${justificadas === 1 ? "falta justificada" : "faltas justificadas"}`
                    : sessoes;
                }}
              />
            )}
          </div>
        </section>

      </main>
    </>
  );
}
