"use client";

import { useEffect, useState, useMemo, useRef, useCallback } from "react";
import { MapPin, ArrowDownAZ, ArrowDownWideNarrow } from "lucide-react";
import Link from "next/link";
import dynamic from "next/dynamic";
import { Navbar } from "@/components/navbar";
import { Skeleton } from "@/components/skeleton";
import { fetchMunicipios, fetchPoliticos, fetchVereadoresCountByState } from "@/lib/api";

const BrazilMapLeaflet = dynamic(
  () => import("@/components/brazil-map-leaflet").then((m) => ({ default: m.BrazilMapLeaflet })),
  { ssr: false }
);

const ESTADOS = [
  "AC","AL","AP","AM","BA","CE","DF","ES","GO","MA","MT","MS","MG","PA","PB",
  "PR","PE","PI","RJ","RN","RS","RO","RR","SC","SP","SE","TO",
];

interface Politico {
  id: number;
  nome: string;
  partido: string | null;
  estado: string | null;
  municipio: string | null;
  cargo_atual: string;
  foto_url: string | null;
  total_bens?: number | null;
}

type SortOption = "nome" | "bens";

function SkeletonCard() {
  return (
    <div className="rounded-lg bg-white ring-1 ring-border p-3">
      <div className="flex items-center gap-3">
        <Skeleton className="w-10 h-10 rounded-full shrink-0" />
        <div className="flex-1 space-y-1.5">
          <Skeleton className="h-4 w-32" />
          <Skeleton className="h-3 w-20" />
        </div>
      </div>
    </div>
  );
}

export default function VereadoresPage() {
  const [uf, setUf] = useState("");
  const [municipios, setMunicipios] = useState<string[]>([]);
  const [municipio, setMunicipio] = useState("");
  const [vereadores, setVereadores] = useState<Politico[]>([]);
  const [loading, setLoading] = useState(false);
  const [loadingMunicipios, setLoadingMunicipios] = useState(false);
  const [partido, setPartido] = useState("");
  const [sort, setSort] = useState<SortOption>("nome");
  const [stateData, setStateData] = useState<Record<string, number>>({});

  const selectorRef = useRef<HTMLDivElement>(null);

  // Load vereador counts by state on mount
  useEffect(() => {
    fetchVereadoresCountByState()
      .then((data) => setStateData(data))
      .catch(() => setStateData({}));
  }, []);

  // Load municipios when UF changes
  useEffect(() => {
    setMunicipios([]);
    setMunicipio("");
    setVereadores([]);
    if (!uf) return;

    setLoadingMunicipios(true);
    fetchMunicipios(uf)
      .then((data: string[]) => setMunicipios(data))
      .catch(() => setMunicipios([]))
      .finally(() => setLoadingMunicipios(false));
  }, [uf]);

  // Load vereadores when municipio changes
  useEffect(() => {
    setVereadores([]);
    setPartido("");
    if (!uf || !municipio) return;

    setLoading(true);
    const params = `cargo=vereador&estado=${encodeURIComponent(uf)}&municipio=${encodeURIComponent(municipio)}&per_page=100`;
    fetchPoliticos(params)
      .then((data: Politico[]) => setVereadores(data))
      .catch(() => setVereadores([]))
      .finally(() => setLoading(false));
  }, [uf, municipio]);

  // Handle map state click
  const handleMapSelectUf = useCallback((selectedUf: string) => {
    setUf(selectedUf);
    // Scroll to the selector area
    setTimeout(() => {
      selectorRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    }, 100);
  }, []);

  // Unique partidos for filter
  const partidos = useMemo(() => {
    const set = new Set<string>();
    vereadores.forEach((v) => {
      if (v.partido) set.add(v.partido);
    });
    return Array.from(set).sort();
  }, [vereadores]);

  // Filtered and sorted list
  const displayed = useMemo(() => {
    let list = vereadores;
    if (partido) {
      list = list.filter((v) => v.partido === partido);
    }
    return [...list].sort((a, b) => {
      if (sort === "bens") {
        return (b.total_bens ?? 0) - (a.total_bens ?? 0);
      }
      return a.nome.localeCompare(b.nome, "pt-BR");
    });
  }, [vereadores, partido, sort]);

  return (
    <>
      <Navbar />

      {/* Hero header */}
      <div className="bg-civic-blue hero-pattern py-10 px-4">
        <div className="max-w-5xl mx-auto animate-fade-in">
          <div className="flex items-center gap-2 mb-2">
            <MapPin className="w-6 h-6 text-white/80" />
            <h1 className="text-2xl font-bold text-white">
              Vereadores do seu Municipio
            </h1>
          </div>
          <p className="text-white/70 text-sm">
            Clique em um estado no mapa ou selecione abaixo para explorar os vereadores.
          </p>
        </div>
      </div>

      {/* Map section */}
      <div className="max-w-4xl mx-auto px-4 py-8">
        <BrazilMapLeaflet
          selectedUf={uf || null}
          onSelectUf={handleMapSelectUf}
          stateData={stateData}
        />
      </div>

      {/* Selector section */}
      <div ref={selectorRef} className="bg-civic-blue-muted/40 py-8 px-4 border-t border-border">
        <div className="max-w-4xl mx-auto">
          <div className="flex flex-col sm:flex-row gap-3 max-w-xl mx-auto">
            <select
              value={uf}
              onChange={(e) => setUf(e.target.value)}
              className="flex-1 px-4 py-3 rounded-lg bg-white text-foreground text-sm shadow-lg border-0 focus:outline-none focus:ring-2 focus:ring-civic-amber"
            >
              <option value="">Selecione o estado</option>
              {ESTADOS.map((estado) => (
                <option key={estado} value={estado}>
                  {estado}
                  {stateData[estado] ? ` (${stateData[estado].toLocaleString("pt-BR")} vereadores)` : ""}
                </option>
              ))}
            </select>

            <select
              value={municipio}
              onChange={(e) => setMunicipio(e.target.value)}
              disabled={!uf || loadingMunicipios}
              className="flex-1 px-4 py-3 rounded-lg bg-white text-foreground text-sm shadow-lg border-0 focus:outline-none focus:ring-2 focus:ring-civic-amber disabled:opacity-50"
            >
              <option value="">
                {loadingMunicipios
                  ? "Carregando municipios..."
                  : "Selecione o municipio"}
              </option>
              {municipios.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Content area */}
      <div className="max-w-4xl mx-auto px-4 py-8">
        {/* Loading skeleton */}
        {loading && (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {Array.from({ length: 9 }).map((_, i) => (
              <SkeletonCard key={i} />
            ))}
          </div>
        )}

        {/* Results */}
        {!loading && vereadores.length > 0 && (
          <>
            {/* Filters bar */}
            <div className="flex flex-col sm:flex-row sm:items-center gap-3 mb-4">
              <p className="text-sm text-muted-foreground">
                {displayed.length} vereador(es)
              </p>
              <div className="flex gap-2 sm:ml-auto">
                {partidos.length > 1 && (
                  <select
                    value={partido}
                    onChange={(e) => setPartido(e.target.value)}
                    className="px-3 py-1.5 rounded-md text-xs bg-white ring-1 ring-border focus:outline-none focus:ring-2 focus:ring-civic-blue"
                  >
                    <option value="">Todos os partidos</option>
                    {partidos.map((p) => (
                      <option key={p} value={p}>
                        {p}
                      </option>
                    ))}
                  </select>
                )}
                <button
                  onClick={() => setSort(sort === "nome" ? "bens" : "nome")}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium bg-white ring-1 ring-border hover:bg-civic-blue-muted/50 transition-colors"
                  title={
                    sort === "nome"
                      ? "Ordenar por bens declarados"
                      : "Ordenar por nome"
                  }
                >
                  {sort === "nome" ? (
                    <>
                      <ArrowDownAZ className="w-3.5 h-3.5" />
                      Nome A-Z
                    </>
                  ) : (
                    <>
                      <ArrowDownWideNarrow className="w-3.5 h-3.5" />
                      Bens
                    </>
                  )}
                </button>
              </div>
            </div>

            {/* Vereadores grid */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
              {displayed.map((v, i) => (
                <Link
                  key={v.id}
                  href={`/politico/${v.id}`}
                  className="block animate-fade-in"
                  style={{ animationDelay: `${Math.min(i, 20) * 20}ms` }}
                >
                  <div className="card-hover rounded-lg bg-white ring-1 ring-border p-3 h-full">
                    <div className="flex items-center gap-3">
                      {v.foto_url ? (
                        <img
                          src={v.foto_url}
                          alt={v.nome}
                          className="w-10 h-10 rounded-full object-cover shrink-0 ring-1 ring-civic-blue-muted"
                        />
                      ) : (
                        <div className="w-10 h-10 rounded-full bg-civic-blue-muted flex items-center justify-center text-civic-blue font-bold text-sm shrink-0">
                          {v.nome.charAt(0)}
                        </div>
                      )}
                      <div className="flex-1 min-w-0">
                        <h3 className="font-semibold text-sm text-foreground truncate">
                          {v.nome}
                        </h3>
                        <div className="flex flex-wrap items-center gap-1 mt-1">
                          {v.partido && (
                            <span className="text-[11px] text-muted-foreground">
                              {v.partido}
                            </span>
                          )}
                          {v.total_bens != null && v.total_bens > 0 && (
                            <span className="text-[11px] text-muted-foreground">
                              {v.partido ? "· " : ""}
                              R${" "}
                              {v.total_bens.toLocaleString("pt-BR", {
                                minimumFractionDigits: 0,
                                maximumFractionDigits: 0,
                              })}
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

        {/* Empty state after selecting municipio */}
        {!loading && municipio && vereadores.length === 0 && (
          <div className="text-center py-12">
            <MapPin className="w-12 h-12 text-muted-foreground/30 mx-auto mb-3" />
            <p className="text-muted-foreground">
              Nenhum vereador encontrado para {municipio} - {uf}.
            </p>
          </div>
        )}

        {/* Prompt when nothing selected */}
        {!loading && !municipio && !uf && (
          <div className="text-center py-12">
            <MapPin className="w-12 h-12 text-muted-foreground/30 mx-auto mb-3" />
            <p className="text-muted-foreground">
              Selecione um estado no mapa acima ou nos seletores para ver os vereadores.
            </p>
          </div>
        )}

        {!loading && uf && !municipio && !loadingMunicipios && (
          <div className="text-center py-12">
            <p className="text-muted-foreground">
              Agora selecione o municipio.
            </p>
          </div>
        )}

        <div className="mt-8 text-center">
          <Link
            href="/"
            className="text-sm text-civic-blue-light hover:text-civic-blue hover:underline underline-offset-2"
          >
            &larr; Voltar para a pagina inicial
          </Link>
        </div>
      </div>
    </>
  );
}
