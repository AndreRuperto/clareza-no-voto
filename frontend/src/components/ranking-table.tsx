"use client";

import Link from "next/link";

export interface RankingItem {
  id: number;
  nome: string;
  partido: string;
  estado: string;
  [key: string]: unknown;
}

interface RankingTableProps {
  data: RankingItem[];
  valueKey: string;
  valueLabel: string;
  formatValue?: (val: unknown) => string;
}

export function RankingTable({
  data,
  valueKey,
  valueLabel,
  formatValue = (v) => String(v),
}: RankingTableProps) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b text-left text-gray-500">
            <th className="py-2 pr-4">#</th>
            <th className="py-2 pr-4">Nome</th>
            <th className="py-2 pr-4">Partido</th>
            <th className="py-2 pr-4">UF</th>
            <th className="py-2 text-right">{valueLabel}</th>
          </tr>
        </thead>
        <tbody>
          {data.map((item, i) => (
            <tr key={item.id} className="border-b hover:bg-gray-50">
              <td className="py-2 pr-4 text-gray-400">{i + 1}</td>
              <td className="py-2 pr-4">
                <Link
                  href={`/politico/${item.id}`}
                  className="text-blue-600 hover:underline"
                >
                  {item.nome}
                </Link>
              </td>
              <td className="py-2 pr-4">{item.partido}</td>
              <td className="py-2 pr-4">{item.estado}</td>
              <td className="py-2 text-right font-semibold">
                {formatValue(item[valueKey])}
              </td>
            </tr>
          ))}
          {data.length === 0 && (
            <tr>
              <td colSpan={5} className="py-8 text-center text-gray-400">
                Sem dados disponíveis
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}
