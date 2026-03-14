"use client";

import { useEffect, useState } from "react";
import { fetchGastos } from "@/lib/api";

export function TabGastos({ politicoId }: { politicoId: number }) {
  const [data, setData] = useState<
    { id: number; data: string; valor: number; categoria: string; fornecedor: string }[]
  >([]);

  useEffect(() => {
    fetchGastos(politicoId).then(setData).catch(() => {});
  }, [politicoId]);

  if (data.length === 0) return <p className="py-4 text-gray-400">Nenhum gasto registrado.</p>;

  const total = data.reduce((s, g) => s + g.valor, 0);

  return (
    <div>
      <p className="text-lg font-semibold mb-3">
        Total: R$ {total.toLocaleString("pt-BR", { minimumFractionDigits: 2 })}
      </p>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b text-left text-gray-500">
              <th className="py-2">Data</th>
              <th className="py-2">Categoria</th>
              <th className="py-2">Fornecedor</th>
              <th className="py-2 text-right">Valor</th>
            </tr>
          </thead>
          <tbody>
            {data.map((g) => (
              <tr key={g.id} className="border-b">
                <td className="py-2">{g.data}</td>
                <td className="py-2">{g.categoria || "-"}</td>
                <td className="py-2">{g.fornecedor || "-"}</td>
                <td className="py-2 text-right">
                  R$ {g.valor.toLocaleString("pt-BR", { minimumFractionDigits: 2 })}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
