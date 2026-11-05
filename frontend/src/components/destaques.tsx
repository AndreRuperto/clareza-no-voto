"use client";

import { useEffect, useState } from "react";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { SkeletonCard } from "@/components/skeleton";
import { fetchDestaques } from "@/lib/api";
import { Wallet, UserX, Vote } from "lucide-react";

interface Destaques {
  top_gastador: { nome: string; partido: string; total_gastos: number } | null;
  mais_faltoso: { nome: string; partido: string; faltas: number } | null;
  votacao_recente: { descricao: string; data: string; resultado: string } | null;
}

export function Destaques() {
  const [data, setData] = useState<Destaques | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchDestaques()
      .then(setData)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  return (
    <section className="py-20 px-4 bg-civic-warm-bg">
      <div className="max-w-6xl mx-auto">
        {/* Section title */}
        <div className="mb-10">
          <h2 className="text-3xl font-bold text-civic-blue">Destaques da semana</h2>
          <p className="text-muted-foreground mt-2">Os números que mais chamaram atenção nos dados oficiais.</p>
        </div>

        {loading ? (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <SkeletonCard />
            <SkeletonCard />
            <SkeletonCard />
          </div>
        ) : !data ? null : (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {/* Top Gastador */}
            <Card
              className="animate-fade-in"
              style={{ animationDelay: "0.1s" }}
            >
              <CardContent className="p-6">
                <div className="w-10 h-10 rounded-lg bg-civic-blue-muted flex items-center justify-center mb-4">
                  <Wallet className="w-5 h-5 text-civic-blue" aria-hidden />
                </div>
                <p className="text-sm font-medium text-muted-foreground mb-1">
                  Maior gasto com a cota
                </p>
                {data.top_gastador ? (
                  <>
                    <p className="text-2xl font-bold text-foreground tabular-nums">
                      R${" "}
                      {data.top_gastador.total_gastos.toLocaleString("pt-BR", {
                        minimumFractionDigits: 2,
                      })}
                    </p>
                    <p className="text-base font-semibold text-foreground mt-2">
                      {data.top_gastador.nome}
                    </p>
                    <Badge variant="secondary" className="mt-1 text-xs">
                      {data.top_gastador.partido}
                    </Badge>
                  </>
                ) : (
                  <p className="text-muted-foreground text-sm">Sem dados</p>
                )}
              </CardContent>
            </Card>

            {/* Mais Faltoso */}
            <Card
              className="animate-fade-in"
              style={{ animationDelay: "0.2s" }}
            >
              <CardContent className="p-6">
                <div className="w-10 h-10 rounded-lg bg-civic-blue-muted flex items-center justify-center mb-4">
                  <UserX className="w-5 h-5 text-civic-blue" aria-hidden />
                </div>
                <p className="text-sm font-medium text-muted-foreground mb-1">
                  Mais faltas em plenário
                </p>
                {data.mais_faltoso ? (
                  <>
                    <p className="text-2xl font-bold text-foreground tabular-nums">
                      {data.mais_faltoso.faltas} faltas
                    </p>
                    <p className="text-base font-semibold text-foreground mt-2">
                      {data.mais_faltoso.nome}
                    </p>
                    <Badge variant="secondary" className="mt-1 text-xs">
                      {data.mais_faltoso.partido}
                    </Badge>
                  </>
                ) : (
                  <p className="text-muted-foreground text-sm">Sem dados</p>
                )}
              </CardContent>
            </Card>

            {/* Votacao Recente */}
            <Card
              className="animate-fade-in"
              style={{ animationDelay: "0.3s" }}
            >
              <CardContent className="p-6">
                <div className="w-10 h-10 rounded-lg bg-civic-blue-muted flex items-center justify-center mb-4">
                  <Vote className="w-5 h-5 text-civic-blue" aria-hidden />
                </div>
                <p className="text-sm font-medium text-muted-foreground mb-1">
                  Votação mais recente
                </p>
                {data.votacao_recente ? (
                  <>
                    <p className="text-base font-semibold text-foreground">
                      {data.votacao_recente.descricao}
                    </p>
                    <p className="text-sm text-muted-foreground mt-1">
                      {data.votacao_recente.data}
                    </p>
                    {data.votacao_recente.resultado && (
                      <Badge variant="outline" className="mt-2 text-xs">
                        {data.votacao_recente.resultado}
                      </Badge>
                    )}
                  </>
                ) : (
                  <p className="text-muted-foreground text-sm">Sem dados</p>
                )}
              </CardContent>
            </Card>
          </div>
        )}
      </div>
    </section>
  );
}
