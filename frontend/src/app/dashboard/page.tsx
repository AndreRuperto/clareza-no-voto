"use client";

import { useEffect, useState } from "react";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Filters } from "@/components/filters";
import { RankingTable } from "@/components/ranking-table";
import { fetchRankingGastos, fetchRankingPresenca } from "@/lib/api";

export default function DashboardPage() {
  const [estado, setEstado] = useState("all");
  const [partido, setPartido] = useState("all");
  const [casa, setCasa] = useState("all");
  const [gastosData, setGastosData] = useState([]);
  const [presencaData, setPresencaData] = useState([]);

  useEffect(() => {
    const params = new URLSearchParams();
    if (estado !== "all") params.set("uf", estado);
    if (casa !== "all") params.set("casa", casa);
    const qs = params.toString();

    fetchRankingGastos(qs).then(setGastosData).catch(() => {});
    fetchRankingPresenca(qs).then(setPresencaData).catch(() => {});
  }, [estado, casa]);

  return (
    <div className="max-w-5xl mx-auto py-8 px-4">
      <h1 className="text-3xl font-bold mb-6">Dashboard</h1>

      <Filters
        estado={estado}
        partido={partido}
        casa={casa}
        onEstadoChange={(v) => setEstado(v || "all")}
        onPartidoChange={(v) => setPartido(v || "all")}
        onCasaChange={(v) => setCasa(v || "all")}
      />

      <Tabs defaultValue="gastos" className="mt-6">
        <TabsList>
          <TabsTrigger value="gastos">Maiores Gastos</TabsTrigger>
          <TabsTrigger value="presenca">Presenca</TabsTrigger>
        </TabsList>
        <TabsContent value="gastos">
          <RankingTable
            data={gastosData}
            valueKey="total_gastos"
            valueLabel="Total Gastos"
            formatValue={(v) =>
              `R$ ${Number(v).toLocaleString("pt-BR", { minimumFractionDigits: 2 })}`
            }
          />
        </TabsContent>
        <TabsContent value="presenca">
          <RankingTable
            data={presencaData}
            valueKey="percentual"
            valueLabel="Presenca %"
            formatValue={(v) => `${v}%`}
          />
        </TabsContent>
      </Tabs>
    </div>
  );
}
