"use client";

import { useSearchParams, useRouter } from "next/navigation";
import { useEffect, useState, Suspense } from "react";
import { ChevronRight, Search, SearchX } from "lucide-react";
import Link from "next/link";
import { Navbar } from "@/components/navbar";
import { Footer } from "@/components/footer";
import { EmptyState } from "@/components/empty-state";
import { Skeleton } from "@/components/skeleton";
import { searchPoliticos, fetchPoliticos } from "@/lib/api";
import { nomeCargo } from "@/lib/cargos";

interface Politico {
  id: number;
  nome: string;
  partido: string | null;
  estado: string | null;
  municipio: string | null;
  cargo_atual: string;
  foto_url: string | null;
}

/** Uma linha da lista (prancha "Lista"): foto quadrada, nome e cargo · partido-UF. */
function LinhaPolitico({ p }: { p: Politico }) {
  const sigla = [p.partido, p.estado].filter(Boolean).join("-");
  const iniciais = p.nome.split(" ").map((x) => x[0]).slice(0, 2).join("");
  return (
    <li className="border-b border-grafite-claro last:border-b-0">
      <Link href={`/politico/${p.id}`} className="flex min-h-[64px] items-center gap-3 px-4 py-2.5 hover:bg-papel">
        {p.foto_url ? (
          // eslint-disable-next-line @next/next/no-img-element -- fotos oficiais de domínios externos variados
          <img src={p.foto_url} alt="" loading="lazy" className="size-11 shrink-0 rounded-lg bg-grafite-claro object-cover object-top" />
        ) : (
          <span aria-hidden className="flex size-11 shrink-0 items-center justify-center rounded-lg bg-grafite-claro text-sm font-bold text-tinta">
            {iniciais}
          </span>
        )}
        <span className="flex min-w-0 flex-1 flex-col">
          <span className="truncate text-[15px] font-semibold text-tinta">{p.nome}</span>
          <span className="truncate text-[13px] text-tinta-2">
            {nomeCargo(p.cargo_atual)}
            {sigla && <> · {sigla}</>}
            {p.municipio && <> · {p.municipio}</>}
          </span>
        </span>
        <ChevronRight aria-hidden className="size-[18px] shrink-0 text-tinta-2" />
      </Link>
    </li>
  );
}

function ListaCarregando() {
  return (
    <ul aria-busy="true" aria-label="Carregando" className="overflow-hidden rounded-xl border border-filete bg-folha">
      {Array.from({ length: 6 }).map((_, i) => (
        <li key={i} className="flex items-center gap-3 border-b border-grafite-claro px-4 py-3 last:border-b-0">
          <Skeleton className="size-11 rounded-lg" />
          <div className="flex-1 space-y-2">
            <Skeleton className="h-4 w-44" />
            <Skeleton className="h-3 w-32" />
          </div>
        </li>
      ))}
    </ul>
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
    fetchPoliticos("limit=200&sort=nome")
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

  const lista = searched ? resultados : allPoliticos;

  return (
    <>
      <Navbar />
      <main className="mx-auto max-w-4xl px-4 pb-16 pt-8">
        <h1 className="text-[32px] font-extrabold leading-tight tracking-tight text-tinta sm:text-[40px]">
          Buscar parlamentar
        </h1>
        <form onSubmit={handleSearch} role="search" className="mt-4 max-w-xl">
          <label htmlFor="busca-pagina" className="text-sm font-semibold text-tinta">
            Nome ou estado
          </label>
          <div className="mt-1.5 flex gap-2">
            <div className="flex min-h-12 flex-1 items-center gap-2 rounded-lg border-[1.5px] border-tinta bg-folha px-3 focus-within:shadow-[0_0_0_2px_var(--folha),0_0_0_4px_var(--tinta),0_0_0_8px_var(--marca-texto)]">
              <Search aria-hidden className="size-5 shrink-0 text-tinta-2" strokeWidth={1.75} />
              <input
                id="busca-pagina"
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Ex.: Tabata, Kim, Erika"
                className="min-w-0 flex-1 bg-transparent text-base text-tinta outline-none focus-visible:shadow-none placeholder:text-tinta-2"
              />
            </div>
            <button type="submit" className="min-h-12 rounded-lg bg-tinta px-5 text-[15px] font-semibold text-folha hover:bg-tinta/90">
              Buscar
            </button>
          </div>
        </form>

        <section aria-live="polite" className="mt-8">
          {loading || (!searched && loadingAll) ? (
            <ListaCarregando />
          ) : searched && resultados.length === 0 ? (
            <EmptyState
              icon={SearchX}
              title="Ninguém com esse nome"
              description={`Não encontramos "${q}". Confira a grafia ou tente só o sobrenome.`}
            />
          ) : lista.length > 0 ? (
            <>
              <p className="mb-3 text-sm text-tinta-2">
                {searched ? (
                  <>
                    <span className="num font-semibold text-tinta">{resultados.length}</span>{" "}
                    {resultados.length === 1 ? "resultado" : "resultados"} para “{q}”
                  </>
                ) : (
                  <>
                    <span className="num font-semibold text-tinta">{allPoliticos.length}</span> parlamentares, em ordem alfabética
                  </>
                )}
              </p>
              <ul className="overflow-hidden rounded-xl border border-filete bg-folha">
                {lista.map((p) => (
                  <LinhaPolitico key={p.id} p={p} />
                ))}
              </ul>
            </>
          ) : null}
        </section>
      </main>
      <Footer />
    </>
  );
}

export default function BuscaPage() {
  return (
    <Suspense
      fallback={
        <main className="mx-auto max-w-4xl px-4 pt-8">
          <ListaCarregando />
        </main>
      }
    >
      <BuscaContent />
    </Suspense>
  );
}
