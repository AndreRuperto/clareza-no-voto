"use client";

import { useEffect, useState, useCallback } from "react";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Button } from "@/components/ui/button";
import { Filters } from "@/components/filters";
import { RankingCard } from "@/components/ranking-card";
import { RankingTable } from "@/components/ranking-table";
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
    <div className="max-w-5xl mx-auto py-8 px-4">
      <h1 className="text-3xl font-bold mb-6">Dashboard</h1>

      {/* Highlight Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 mb-8">
        <RankingCard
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
          color="text-red-600"
        />
        <RankingCard
          title="Mais Faltoso"
          value={
            maisFaltoso ? `${maisFaltoso.percentual ?? 0}%` : "-"
          }
          subtitle={
            maisFaltoso
              ? `${maisFaltoso.nome} (${maisFaltoso.partido})`
              : "Sem dados"
          }
          color="text-yellow-600"
        />
        <RankingCard
          title="Políticos no Ranking"
          value={String(totalPoliticos)}
          subtitle="Listados com os filtros atuais"
          color="text-blue-600"
        />
      </div>

      {/* Filters */}
      <Filters
        estado={estado}
        partido={partido}
        casa={casa}
        onEstadoChange={(v) => setEstado(v || "all")}
        onPartidoChange={(v) => setPartido(v || "all")}
        onCasaChange={(v) => setCasa(v || "all")}
      />

      {/* Rankings Tabs */}
      <Tabs
        defaultValue="gastos"
        className="mt-6"
        onValueChange={(v: string | number) => setTab(String(v))}
      >
        <TabsList>
          <TabsTrigger value="gastos">Gastos</TabsTrigger>
          <TabsTrigger value="presenca">Presença</TabsTrigger>
        </TabsList>
        <TabsContent value="gastos" className="mt-4">
          {loading ? (
            <p className="text-gray-400 py-8 text-center">Carregando...</p>
          ) : (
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
          )}
        </TabsContent>
        <TabsContent value="presenca" className="mt-4">
          {loading ? (
            <p className="text-gray-400 py-8 text-center">Carregando...</p>
          ) : (
            <RankingTable
              data={presencaData}
              valueKey="percentual"
              valueLabel="Presença %"
              formatValue={(v) => `${v}%`}
            />
          )}
        </TabsContent>
      </Tabs>

      {/* Pagination */}
      <div className="flex justify-center gap-4 mt-6">
        <Button
          variant="outline"
          size="sm"
          disabled={page <= 1}
          onClick={() => setPage((p) => Math.max(1, p - 1))}
        >
          Anterior
        </Button>
        <span className="text-sm text-gray-500 self-center">
          Página {page}
        </span>
        <Button
          variant="outline"
          size="sm"
          disabled={
            (tab === "gastos" && gastosData.length < pageSize) ||
            (tab === "presenca" && presencaData.length < pageSize)
          }
          onClick={() => setPage((p) => p + 1)}
        >
          Próxima
        </Button>
      </div>
    </div>
  );
}
