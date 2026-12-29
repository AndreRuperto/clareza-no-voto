"use client";

import { Suspense, useEffect, useState, useMemo, useRef } from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { ChevronRight, MapPin } from "lucide-react";
import Link from "next/link";
import { FotoPolitico } from "@/components/foto-politico";
import { Navbar } from "@/components/navbar";
import { Footer } from "@/components/footer";
import { EmptyState } from "@/components/empty-state";
import { Numero } from "@/components/ui/numero";
import { Skeleton } from "@/components/skeleton";
import { BrazilMap } from "@/components/brazil-map";
import { LocationSelect } from "@/components/location-select";
import { ESTADOS } from "@/lib/estados";
import { fetchMunicipios, fetchPoliticos, fetchVereadoresCountByState } from "@/lib/api";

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

function ListaCarregando() {
  return (
    <ul aria-busy="true" aria-label="Carregando vereadores" className="overflow-hidden rounded-xl border border-filete bg-folha">
      {Array.from({ length: 6 }).map((_, i) => (
        <li key={i} className="flex items-center gap-3 border-b border-grafite-claro px-4 py-3 last:border-b-0">
          <Skeleton className="size-11 rounded-lg" />
          <div className="flex-1 space-y-2">
            <Skeleton className="h-4 w-44" />
            <Skeleton className="h-3 w-28" />
          </div>
        </li>
      ))}
    </ul>
  );
}

function Passo({ n, children }: { n: number; children: React.ReactNode }) {
  return (
    <div className="flex gap-3">
      <span aria-hidden className="num mt-[42px] flex size-7 shrink-0 items-center justify-center rounded-full bg-tinta text-sm font-semibold text-folha">
        {n}
      </span>
      <div className="min-w-0 flex-1">{children}</div>
    </div>
  );
}

const SEM_MUNICIPIOS: string[] = [];
const SEM_VEREADORES: Politico[] = [];

function Vereadores() {
  const params = useSearchParams();
  const pathname = usePathname();
  const router = useRouter();

  // O endereço é a única fonte das escolhas: dá para compartilhar e voltar
  const ufUrl = params.get("estado")?.toUpperCase() ?? "";
  const uf = ESTADOS.some((e) => e.uf === ufUrl) ? ufUrl : "";
  const municipio = uf ? params.get("municipio") ?? "" : "";
  const partido = municipio ? params.get("partido") ?? "" : "";
  const sort: SortOption = params.get("ordem") === "bens" ? "bens" : "nome";

  // Cada resposta guarda de que lugar ela é: nada de um município aparece sob outro
  const [respostaMunicipios, setRespostaMunicipios] = useState<{ uf: string; lista: string[] } | null>(null);
  const [respostaVereadores, setRespostaVereadores] = useState<{ local: string; lista: Politico[] } | null>(null);
  const local = municipio ? `${uf}|${municipio}` : "";
  const loadingMunicipios = !!uf && respostaMunicipios?.uf !== uf;
  const loading = !!local && respostaVereadores?.local !== local;
  const municipios = respostaMunicipios?.uf === uf ? respostaMunicipios.lista : SEM_MUNICIPIOS;
  const vereadores = local && respostaVereadores?.local === local ? respostaVereadores.lista : SEM_VEREADORES;
  const [stateData, setStateData] = useState<Record<string, number>>({});

  const selectorRef = useRef<HTMLDivElement>(null);

  // Load vereador counts by state on mount
  useEffect(() => {
    fetchVereadoresCountByState()
      .then((data) => setStateData(data))
      .catch(() => setStateData({}));
  }, []);

  function irPara(mudancas: Partial<Record<"estado" | "municipio" | "partido" | "ordem", string>>) {
    const p = new URLSearchParams(params.toString());
    // O município depende do estado, e o partido, da lista do município
    if ("estado" in mudancas) p.delete("municipio");
    if ("estado" in mudancas || "municipio" in mudancas) p.delete("partido");
    for (const [k, v] of Object.entries(mudancas)) {
      if (v) p.set(k, v);
      else p.delete(k);
    }
    const s = p.toString();
    router.replace(s ? `${pathname}?${s}` : pathname, { scroll: false });
  }

  function trocarUf(nova: string) {
    if (nova !== uf) irPara({ estado: nova });
  }

  function trocarMunicipio(novo: string) {
    if (novo !== municipio) irPara({ municipio: novo });
  }

  // Load municipios when UF changes
  useEffect(() => {
    if (!uf) return;
    let ativo = true;
    fetchMunicipios(uf)
      .then((lista: string[]) => { if (ativo) setRespostaMunicipios({ uf, lista }); })
      .catch(() => { if (ativo) setRespostaMunicipios({ uf, lista: [] }); });
    return () => { ativo = false; };
  }, [uf]);

  // Load vereadores when municipio changes
  useEffect(() => {
    if (!uf || !municipio) return;
    let ativo = true;
    const consulta = `cargo=vereador&estado=${encodeURIComponent(uf)}&municipio=${encodeURIComponent(municipio)}&per_page=100`;
    const pedido = `${uf}|${municipio}`;
    fetchPoliticos(consulta)
      .then((lista: Politico[]) => { if (ativo) setRespostaVereadores({ local: pedido, lista }); })
      .catch(() => { if (ativo) setRespostaVereadores({ local: pedido, lista: [] }); });
    return () => { ativo = false; };
  }, [uf, municipio]);

  // Handle map state click
  function handleMapSelectUf(selectedUf: string) {
    trocarUf(selectedUf);
    // Scroll to the selector area
    setTimeout(() => {
      selectorRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    }, 100);
  }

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

  const bens = (v: number) => `R$ ${v.toLocaleString("pt-BR", { maximumFractionDigits: 0 })}`;
  const botaoOrdem = (ativo: boolean) =>
    `min-h-10 rounded-md px-3 text-sm ${ativo ? "bg-folha font-semibold text-tinta shadow-[0_1px_2px_rgba(20,33,61,.12)]" : "font-medium text-tinta-2"}`;

  return (
      <main className="mx-auto max-w-5xl px-4 pb-16 pt-8">
        <h1 className="text-[32px] font-extrabold leading-tight tracking-tight text-tinta sm:text-[40px]">
          Vereadores
        </h1>
        <p className="mt-2 max-w-prose text-base text-tinta-2">
          Escolha o estado no mapa ou na lista e depois o município para ver quem são os vereadores.
        </p>

        <div className="mt-6 grid gap-6 lg:grid-cols-[1.35fr_1fr] lg:items-start">
          {/* No celular os seletores vêm antes do mapa: são o caminho mais rápido */}
          <section aria-label="Mapa dos estados" className="order-2 min-w-0 rounded-xl border border-filete bg-folha p-4 lg:order-1">
            <BrazilMap selectedUf={uf || null} onSelectUf={handleMapSelectUf} stateData={stateData} />
          </section>

          <section ref={selectorRef} aria-label="Escolher local" className="order-1 flex min-w-0 flex-col gap-5 lg:order-2">
            <Passo n={1}>
              <LocationSelect
                id="estado-vereadores"
                label="Estado"
                placeholder="Selecione o estado"
                value={uf}
                onValueChange={trocarUf}
                options={ESTADOS.filter(estado => stateData[estado.uf] > 0).map(estado => ({
                  value: estado.uf,
                  label: estado.nome,
                  description: `${stateData[estado.uf].toLocaleString("pt-BR")} vereadores`,
                  flag: `/flags/${estado.uf.toLowerCase()}.svg`,
                }))}
              />
            </Passo>
            <Passo n={2}>
              <LocationSelect
                id="municipio-vereadores"
                label="Município"
                placeholder={!uf ? "Escolha o estado primeiro" : loadingMunicipios ? "Carregando municípios…" : "Selecione o município"}
                value={municipio}
                onValueChange={trocarMunicipio}
                disabled={!uf || loadingMunicipios}
                options={municipios.map(nome => ({ value: nome, label: nome }))}
              />
            </Passo>
          </section>
        </div>

        <section aria-live="polite" aria-label="Vereadores" className="mt-8">
          {loading ? (
            <ListaCarregando />
          ) : vereadores.length > 0 ? (
            <>
              <div className="mb-3 flex flex-col gap-3 sm:flex-row sm:items-end">
                <div>
                  <h2 className="text-2xl font-extrabold tracking-tight text-tinta">
                    {municipio} <span className="font-sans text-base font-normal text-tinta-2 [font-stretch:100%]">· {uf}</span>
                  </h2>
                  <p className="text-sm text-tinta-2">
                    <span className="num font-semibold text-tinta">{displayed.length}</span>{" "}
                    {displayed.length === 1 ? "vereador" : "vereadores"}
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-2 sm:ml-auto">
                  {partidos.length > 1 && (
                    <>
                      <label htmlFor="filtro-partido-vereadores" className="sr-only">Partido</label>
                      <select
                        id="filtro-partido-vereadores"
                        value={partido}
                        onChange={(e) => irPara({ partido: e.target.value })}
                        className="min-h-11 rounded-lg border border-input bg-folha px-3 text-sm text-tinta"
                      >
                        <option value="">Todos os partidos</option>
                        {partidos.map((p) => (
                          <option key={p} value={p}>{p}</option>
                        ))}
                      </select>
                    </>
                  )}
                  <div role="group" aria-label="Ordenar por" className="flex rounded-lg bg-grafite-claro p-0.5">
                    <button type="button" aria-pressed={sort === "nome"} onClick={() => irPara({ ordem: "" })} className={botaoOrdem(sort === "nome")}>
                      Nome
                    </button>
                    <button type="button" aria-pressed={sort === "bens"} onClick={() => irPara({ ordem: "bens" })} className={botaoOrdem(sort === "bens")}>
                      Bens declarados
                    </button>
                  </div>
                </div>
              </div>

              <ul className="overflow-hidden rounded-xl border border-filete bg-folha">
                {displayed.map((v) => {
                  return (
                    <li key={v.id} className="border-b border-grafite-claro last:border-b-0">
                      <Link href={`/politico/${v.id}`} className="flex min-h-[64px] items-center gap-3 px-4 py-2.5 hover:bg-papel">
                        <FotoPolitico url={v.foto_url} nome={v.nome} className="size-11 text-sm" />
                        <span className="flex min-w-0 flex-1 flex-col">
                          <span className="truncate text-[15px] font-semibold text-tinta">{v.nome}</span>
                          <span className="truncate text-[13px] text-tinta-2">Vereador{v.partido && <> · {v.partido}</>}</span>
                        </span>
                        {v.total_bens != null && v.total_bens > 0 && (
                          <span className="flex shrink-0 flex-col items-end">
                            <span className="num text-sm font-semibold text-tinta"><Numero>{bens(v.total_bens)}</Numero></span>
                            <span className="text-[11px] text-tinta-2">bens declarados</span>
                          </span>
                        )}
                        <ChevronRight aria-hidden className="size-[18px] shrink-0 text-tinta-2" />
                      </Link>
                    </li>
                  );
                })}
              </ul>
              <p className="mt-3 text-xs text-tinta-2">Fonte: TSE, candidaturas e bens declarados na eleição municipal.</p>
            </>
          ) : municipio ? (
            <EmptyState
              icon={MapPin}
              title="Nenhum vereador encontrado"
              description={`Não há vereadores de ${municipio} (${uf}) na nossa base.`}
            />
          ) : null}
        </section>
      </main>
  );
}

export default function VereadoresPage() {
  return (
    <>
      <Navbar />
      <Suspense fallback={<main className="mx-auto max-w-5xl px-4 pt-8"><ListaCarregando /></main>}>
        <Vereadores />
      </Suspense>
      <Footer />
    </>
  );
}
