"use client";

import { useSearchParams, useRouter } from "next/navigation";
import { useEffect, useState, Suspense } from "react";
import { searchPoliticos } from "@/lib/api";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Search } from "lucide-react";
import Link from "next/link";

interface Politico {
  id: number;
  nome: string;
  partido: string | null;
  estado: string | null;
  cargo_atual: string;
  foto_url: string | null;
}

function BuscaContent() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const q = searchParams.get("q") || "";
  const [query, setQuery] = useState(q);
  const [resultados, setResultados] = useState<Politico[]>([]);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);

  useEffect(() => {
    setQuery(q);
    if (q.length >= 2) {
      setLoading(true);
      searchPoliticos(q)
        .then((data) => {
          setResultados(data);
          setSearched(true);
        })
        .finally(() => setLoading(false));
    }
  }, [q]);

  function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    if (query.trim().length >= 2) {
      router.push(`/busca?q=${encodeURIComponent(query.trim())}`);
    }
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="bg-blue-900 text-white py-12 px-4">
        <div className="max-w-4xl mx-auto">
          <h1 className="text-3xl font-bold mb-4">Buscar político</h1>
          <form onSubmit={handleSearch} className="relative max-w-xl">
            <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-blue-300" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Digite o nome do deputado, senador..."
              className="w-full pl-12 pr-4 py-3 rounded-lg bg-blue-800 text-white text-lg placeholder:text-blue-300 border border-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-400"
              autoFocus
            />
          </form>
          {q && (
            <p className="text-blue-200 mt-3">
              Resultados para &quot;{q}&quot;
            </p>
          )}
        </div>
      </div>

      <div className="max-w-4xl mx-auto px-4 py-8">
        {loading && (
          <p className="text-center text-gray-500 py-12">Buscando...</p>
        )}

        {!loading && searched && resultados.length === 0 && (
          <div className="text-center py-12">
            <p className="text-gray-500 text-lg">
              Nenhum político encontrado para &quot;{q}&quot;
            </p>
            <p className="text-gray-400 mt-2">
              Verifique a grafia ou tente outro nome
            </p>
          </div>
        )}

        {!loading && resultados.length > 0 && (
          <div className="space-y-3">
            <p className="text-sm text-gray-500 mb-4">
              {resultados.length} resultado(s) encontrado(s)
            </p>
            {resultados.map((p) => (
              <Link key={p.id} href={`/politico/${p.id}`} className="block">
                <Card className="p-5 hover:shadow-md transition-shadow cursor-pointer">
                  <div className="flex items-center gap-4">
                    {p.foto_url ? (
                      <img
                        src={p.foto_url}
                        alt={p.nome}
                        className="w-16 h-16 rounded-full object-cover shrink-0"
                      />
                    ) : (
                      <div className="w-16 h-16 rounded-full bg-blue-100 flex items-center justify-center text-blue-700 font-bold text-xl shrink-0">
                        {p.nome.charAt(0)}
                      </div>
                    )}
                    <div className="flex-1 min-w-0">
                      <h3 className="font-semibold text-lg text-gray-900">{p.nome}</h3>
                      <div className="flex flex-wrap gap-2 mt-1.5">
                        <Badge variant="secondary">{p.cargo_atual.charAt(0).toUpperCase() + p.cargo_atual.slice(1)}</Badge>
                        {p.partido && <Badge variant="outline">{p.partido}</Badge>}
                        {p.estado && <Badge variant="outline">{p.estado}</Badge>}
                      </div>
                    </div>
                  </div>
                </Card>
              </Link>
            ))}
          </div>
        )}

        <div className="mt-8 text-center">
          <Link href="/" className="text-blue-600 hover:underline">
            ← Voltar para a página inicial
          </Link>
        </div>
      </div>
    </div>
  );
}

export default function BuscaPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-gray-50 flex items-center justify-center">Carregando...</div>}>
      <BuscaContent />
    </Suspense>
  );
}
