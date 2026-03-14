"use client";

import { useEffect, useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { fetchDestaques } from "@/lib/api";

interface Destaques {
  top_gastador: { nome: string; partido: string; total_gastos: number } | null;
  mais_faltoso: { nome: string; partido: string; faltas: number } | null;
  votacao_recente: { descricao: string; data: string; resultado: string } | null;
}

export function Destaques() {
  const [data, setData] = useState<Destaques | null>(null);

  useEffect(() => {
    fetchDestaques().then(setData).catch(() => {});
  }, []);

  if (!data) return null;

  return (
    <section className="py-16 px-4 bg-gray-50">
      <div className="max-w-5xl mx-auto">
        <h2 className="text-3xl font-bold text-center mb-8">Destaques</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <Card>
            <CardHeader>
              <CardTitle className="text-sm text-gray-500">
                Maior Gastador
              </CardTitle>
            </CardHeader>
            <CardContent>
              {data.top_gastador ? (
                <>
                  <p className="text-lg font-semibold">
                    {data.top_gastador.nome}
                  </p>
                  <p className="text-sm text-gray-500">
                    {data.top_gastador.partido}
                  </p>
                  <p className="text-2xl font-bold text-red-600 mt-2">
                    R${" "}
                    {data.top_gastador.total_gastos.toLocaleString("pt-BR", {
                      minimumFractionDigits: 2,
                    })}
                  </p>
                </>
              ) : (
                <p className="text-gray-400">Sem dados</p>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-sm text-gray-500">
                Mais Faltoso
              </CardTitle>
            </CardHeader>
            <CardContent>
              {data.mais_faltoso ? (
                <>
                  <p className="text-lg font-semibold">
                    {data.mais_faltoso.nome}
                  </p>
                  <p className="text-sm text-gray-500">
                    {data.mais_faltoso.partido}
                  </p>
                  <p className="text-2xl font-bold text-orange-600 mt-2">
                    {data.mais_faltoso.faltas} faltas
                  </p>
                </>
              ) : (
                <p className="text-gray-400">Sem dados</p>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-sm text-gray-500">
                Votacao Recente
              </CardTitle>
            </CardHeader>
            <CardContent>
              {data.votacao_recente ? (
                <>
                  <p className="text-lg font-semibold">
                    {data.votacao_recente.descricao}
                  </p>
                  <p className="text-sm text-gray-500">
                    {data.votacao_recente.data}
                  </p>
                </>
              ) : (
                <p className="text-gray-400">Sem dados</p>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </section>
  );
}
