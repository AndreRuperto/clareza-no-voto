"use client";

import { useEffect, useState } from "react";
import { fetchGastos } from "@/lib/api";

interface Gasto {
  id: number;
  data: string;
  valor: number;
  categoria: string;
  fornecedor: string;
  atipico?: boolean;
}

export function TabGastos({ politicoId }: { politicoId: number }) {
  const [data, setData] = useState<Gasto[]>([]);

  useEffect(() => {
    fetchGastos(politicoId).then(setData).catch(() => {});
  }, [politicoId]);

  if (data.length === 0)
    return <p className="py-4 text-gray-400">Nenhum gasto registrado.</p>;

  const total = data.reduce((s, g) => s + g.valor, 0);

  // Summary by category
  const byCategory: Record<string, number> = {};
  for (const g of data) {
    const cat = g.categoria || "Outros";
    byCategory[cat] = (byCategory[cat] || 0) + g.valor;
  }
  const categories = Object.entries(byCategory).sort((a, b) => b[1] - a[1]);
  const maxCatValue = categories.length > 0 ? categories[0][1] : 1;

  return (
    <div>
      <p className="text-lg font-semibold mb-3">
        Total: R$ {total.toLocaleString("pt-BR", { minimumFractionDigits: 2 })}
      </p>

      {/* Category summary */}
      {categories.length > 1 && (
        <div className="mb-6 space-y-2">
          <p className="text-sm font-medium text-gray-500 mb-2">
            Gastos por Categoria
          </p>
          {categories.map(([cat, val]) => (
            <div key={cat} className="flex items-center gap-3">
              <span className="text-sm w-36 truncate" title={cat}>
                {cat}
              </span>
              <div className="flex-1 h-4 bg-gray-100 rounded overflow-hidden">
                <div
                  className="h-full bg-blue-500 rounded"
                  style={{ width: `${(val / maxCatValue) * 100}%` }}
                />
              </div>
              <span className="text-sm text-gray-600 w-28 text-right">
                R$ {val.toLocaleString("pt-BR", { minimumFractionDigits: 2 })}
              </span>
            </div>
          ))}
        </div>
      )}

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
              <tr
                key={g.id}
                className={`border-b ${g.atipico ? "bg-red-50" : ""}`}
              >
                <td className="py-2">{g.data}</td>
                <td className="py-2">{g.categoria || "-"}</td>
                <td className="py-2">{g.fornecedor || "-"}</td>
                <td
                  className={`py-2 text-right ${
                    g.atipico ? "text-red-600 font-semibold" : ""
                  }`}
                >
                  R${" "}
                  {g.valor.toLocaleString("pt-BR", {
                    minimumFractionDigits: 2,
                  })}
                  {g.atipico && (
                    <span className="ml-1 text-xs text-red-500" title="Gasto atipico">
                      !
                    </span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
