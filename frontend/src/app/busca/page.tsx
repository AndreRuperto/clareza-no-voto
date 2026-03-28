"use client";

import { useSearchParams, useRouter } from "next/navigation";
import { useEffect, useState, Suspense } from "react";
import { Search, SearchX } from "lucide-react";
import Link from "next/link";
import { Navbar } from "@/components/navbar";
import { EmptyState } from "@/components/empty-state";
import { Skeleton } from "@/components/skeleton";
import { searchPoliticos, fetchPoliticos } from "@/lib/api";

interface Politico {
  id: number;
  nome: string;
  partido: string | null;
  estado: string | null;
  municipio: string | null;
  cargo_atual: string;
  foto_url: string | null;
}

function SkeletonResultCard() {
  return (
    <div className="rounded-xl bg-white ring-1 ring-border p-5">
      <div className="flex items-center gap-4">
        <Skeleton className="w-16 h-16 rounded-full shrink-0" />
        <div className="flex-1 space-y-2">
          <Skeleton className="h-5 w-40" />
          <div className="flex gap-2">
            <Skeleton className="h-5 w-16 rounded-full" />
            <Skeleton className="h-5 w-12 rounded-full" />
            <Skeleton className="h-5 w-12 rounded-full" />
          </div>
        </div>
      </div>
    </div>
  );
}

function BuscaContent() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const q = searchParams.get("q") || "";
  const [query, setQuery] = useState(q);
  const [resultados, setResultados] = useState<Politico[]>([]);
  const [allPoliticos, setAllPoliticos] = useState<Politico[]>([]);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);
  const [loadingAll, setLoadingAll] = useState(true);

  // Load all politicians alphabetically on mount
  useEffect(() => {
    fetchPoliticos("limit=600&sort=nome")
      .then((data: Politico[]) => {
        const sorted = [...data].sort((a, b) => a.nome.localeCompare(b.nome, "pt-BR"));
        setAllPoliticos(sorted);
      })
      .catch(() => {})
      .finally(() => setLoadingAll(false));
  }, []);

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
    } else {
      setResultados([]);
      setSearched(false);
    }
  }, [q]);

  function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    if (query.trim().length >= 2) {
      router.push(`/busca?q=${encodeURIComponent(query.trim())}`);
    }
  }

  return (
    <>
      <Navbar />

      {/* Search header strip */}
      <div className="bg-civic-blue hero-pattern py-10 px-4">
        <div className="max-w-4xl mx-auto animate-fade-in">
          <h1 className="text-2xl font-bold text-white mb-4">
            Buscar político
          </h1>
          <form onSubmit={handleSearch} className="relative max-w-xl">
            <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-muted-foreground" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Digite o nome do deputado, senador..."
              className="w-full pl-12 pr-4 py-3.5 rounded-full bg-white text-foreground text-lg placeholder:text-muted-foreground shadow-lg border-0 focus:outline-none focus:ring-2 focus:ring-civic-amber"
              autoFocus
            />
          </form>
          {q && (
            <p className="text-white/70 mt-3 text-sm">
              Resultados para &quot;{q}&quot;
            </p>
          )}
        </div>
      </div>

      {/* Results */}
      <div className="max-w-4xl mx-auto px-4 py-8">
        {/* Loading */}
        {loading && (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <SkeletonResultCard />
            <SkeletonResultCard />
            <SkeletonResultCard />
            <SkeletonResultCard />
          </div>
        )}

        {/* No results */}
        {!loading && searched && resultados.length === 0 && (
          <EmptyState
            icon={SearchX}
            title="Nenhum político encontrado"
            description={`Não encontramos resultados para "${q}". Verifique a grafia ou tente outro nome.`}
          />
        )}

        {/* Results grid */}
        {!loading && resultados.length > 0 && (
          <>
            <p className="text-sm text-muted-foreground mb-4">
              {resultados.length} resultado(s) encontrado(s)
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {resultados.map((p, i) => (
                <Link
                  key={p.id}
                  href={`/politico/${p.id}`}
                  className="block animate-fade-in"
                  style={{ animationDelay: `${i * 50}ms` }}
                >
                  <div className="card-hover rounded-xl bg-white ring-1 ring-border p-5 h-full">
                    <div className="flex items-center gap-4">
                      {p.foto_url ? (
                        <img
                          src={p.foto_url}
                          alt={p.nome}
                          className="w-16 h-16 rounded-full object-cover shrink-0 ring-2 ring-civic-blue-muted"
                        />
                      ) : (
                        <div className="w-16 h-16 rounded-full bg-civic-blue-muted flex items-center justify-center text-civic-blue font-bold text-xl shrink-0">
                          {p.nome.charAt(0)}
                        </div>
                      )}
                      <div className="flex-1 min-w-0">
                        <h3 className="font-semibold text-foreground truncate">
                          {p.nome}
                        </h3>
                        <div className="flex flex-wrap gap-1.5 mt-2">
                          <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-civic-blue-muted text-civic-blue">
                            {p.cargo_atual.charAt(0).toUpperCase() +
                              p.cargo_atual.slice(1)}
                          </span>
                          {p.partido && (
                            <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-civic-warm-100 text-foreground/70">
                              {p.partido}
                            </span>
                          )}
                          {p.estado && (
                            <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-civic-warm-100 text-foreground/70">
                              {p.estado}
                            </span>
                          )}
                          {p.municipio && (
                            <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-civic-warm-100 text-foreground/70">
                              {p.municipio}
                            </span>
                          )}
                        </div>
                      </div>
                    </div>
                  </div>
                </Link>
              ))}
            </div>
          </>
        )}

        {/* Alphabetical listing when no search */}
        {!loading && !searched && !loadingAll && allPoliticos.length > 0 && (
          <>
            <p className="text-sm text-muted-foreground mb-4">
              {allPoliticos.length} políticos — ordem alfabética
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {allPoliticos.map((p, i) => (
                <Link
                  key={p.id}
                  href={`/politico/${p.id}`}
                  className="block animate-fade-in"
                  style={{ animationDelay: `${Math.min(i, 20) * 30}ms` }}
                >
                  <div className="card-hover rounded-xl bg-white ring-1 ring-border p-5 h-full">
                    <div className="flex items-center gap-4">
                      {p.foto_url ? (
                        <img
                          src={p.foto_url}
                          alt={p.nome}
                          className="w-16 h-16 rounded-full object-cover shrink-0 ring-2 ring-civic-blue-muted"
                        />
                      ) : (
                        <div className="w-16 h-16 rounded-full bg-civic-blue-muted flex items-center justify-center text-civic-blue font-bold text-xl shrink-0">
                          {p.nome.charAt(0)}
                        </div>
                      )}
                      <div className="flex-1 min-w-0">
                        <h3 className="font-semibold text-foreground truncate">
                          {p.nome}
                        </h3>
                        <div className="flex flex-wrap gap-1.5 mt-2">
                          <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-civic-blue-muted text-civic-blue">
                            {p.cargo_atual.charAt(0).toUpperCase() +
                              p.cargo_atual.slice(1)}
                          </span>
                          {p.partido && (
                            <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-civic-warm-100 text-foreground/70">
                              {p.partido}
                            </span>
                          )}
                          {p.estado && (
                            <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-civic-warm-100 text-foreground/70">
                              {p.estado}
                            </span>
                          )}
                          {p.municipio && (
                            <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-civic-warm-100 text-foreground/70">
                              {p.municipio}
                            </span>
                          )}
                        </div>
                      </div>
                    </div>
                  </div>
                </Link>
              ))}
            </div>
          </>
        )}

        {/* Loading all */}
        {!searched && loadingAll && (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {Array.from({ length: 8 }).map((_, i) => (
              <SkeletonResultCard key={i} />
            ))}
          </div>
        )}

        <div className="mt-8 text-center">
          <Link
            href="/"
            className="text-sm text-civic-blue-light hover:text-civic-blue hover:underline underline-offset-2"
          >
            ← Voltar para a página inicial
          </Link>
        </div>
      </div>
    </>
  );
}

export default function BuscaPage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen bg-civic-warm-bg flex items-center justify-center text-muted-foreground">
          Carregando...
        </div>
      }
    >
      <BuscaContent />
    </Suspense>
  );
}
