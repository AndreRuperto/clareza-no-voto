"use client";

import { useSearchParams, useRouter, usePathname } from "next/navigation";
import { useEffect, useMemo, useRef, useState, Suspense } from "react";
import { ChevronRight, MapPin, Search, SearchX, SlidersHorizontal, X } from "lucide-react";
import Link from "next/link";
import { Navbar } from "@/components/navbar";
import { Footer } from "@/components/footer";
import { EmptyState } from "@/components/empty-state";
import { Skeleton } from "@/components/skeleton";
import { Select, SelectContent, SelectItem, SelectTrigger } from "@/components/ui/select";
import { fetchMunicipios, fetchOpcoesFiltro, fetchPoliticos, fetchPoliticosTotal, type OpcaoFiltro } from "@/lib/api";
import { nomeCargo } from "@/lib/cargos";
import { ESTADOS, estadoPorNome } from "@/lib/estados";

interface Politico {
  id: number;
  nome: string;
  partido: string | null;
  estado: string | null;
  municipio: string | null;
  cargo_atual: string;
  foto_url: string | null;
}

const POR_PAGINA = 30;
const TODOS = "todos";
const FILTROS = ["cargo", "estado", "partido", "municipio"] as const;
type Filtro = (typeof FILTROS)[number];

const numero = new Intl.NumberFormat("pt-BR");
/** Espera depois da última tecla antes de buscar. */
const ESPERA_DIGITACAO = 300;

/** O termo que vai para o endereço: sem espaços nas pontas e só a partir de 2 letras. */
function termoBusca(texto: string) {
  const t = texto.trim();
  return t.length >= 2 ? t : "";
}

/** Uma linha da lista (prancha "Lista"): foto quadrada, nome e cargo · partido-UF. */
/** "3 senadores, 39 deputados federais e 5.127 vereadores": quem está no Congresso vem primeiro. */
function ContagemPorCargo({ porCargo }: { porCargo: Record<string, number> }) {
  const nomes: [string, string, string][] = [
    ["senador", "senador", "senadores"],
    ["deputado", "deputado federal", "deputados federais"],
    ["vereador", "vereador", "vereadores"],
  ];
  const conhecidos = new Set(nomes.map(([c]) => c));
  const outros = Object.entries(porCargo).filter(([c]) => !conhecidos.has(c)).reduce((s, [, n]) => s + n, 0);
  const partes = nomes
    .filter(([c]) => porCargo[c])
    .map(([c, um, varios]) => ({ n: porCargo[c], rotulo: porCargo[c] === 1 ? um : varios }));
  if (outros) partes.push({ n: outros, rotulo: outros === 1 ? "outro" : "outros" });
  return (
    <>
      {partes.map((p, i) => (
        <span key={p.rotulo}>
          {i > 0 && (i === partes.length - 1 ? " e " : ", ")}
          <span className="num font-semibold text-tinta">{numero.format(p.n)}</span> {p.rotulo}
        </span>
      ))}
    </>
  );
}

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

/** Um seletor do painel de filtros, com "Todos" como primeira opção. */
function CampoFiltro({ id, rotulo, valor, opcoes, onChange, desabilitado, dica }: {
  id: string;
  rotulo: string;
  valor: string;
  opcoes: { valor: string; rotulo: string }[];
  onChange: (v: string) => void;
  desabilitado?: boolean;
  dica?: string;
}) {
  const atual = opcoes.find((o) => o.valor === valor);
  return (
    <div className="flex min-w-0 flex-col gap-1.5">
      <span id={`${id}-rotulo`} className="text-[13px] font-semibold text-tinta">{rotulo}</span>
      <Select value={valor || TODOS} onValueChange={(v) => onChange(!v || v === TODOS ? "" : String(v))} disabled={desabilitado}>
        <SelectTrigger
          aria-labelledby={`${id}-rotulo`}
          className="w-full bg-folha text-[15px] text-tinta data-[size=default]:h-11 disabled:opacity-100 disabled:text-tinta-2"
        >
          <span className="truncate">{atual ? atual.rotulo : desabilitado && dica ? dica : "Todos"}</span>
        </SelectTrigger>
        <SelectContent>
          <SelectItem value={TODOS}>Todos</SelectItem>
          {opcoes.map((o) => (
            <SelectItem key={o.valor} value={o.valor}>{o.rotulo}</SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  );
}

function BuscaContent() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const pathname = usePathname();

  const q = searchParams.get("q") || "";
  const filtros = useMemo(
    () => Object.fromEntries(FILTROS.map((f) => [f, searchParams.get(f) || ""])) as Record<Filtro, string>,
    [searchParams],
  );
  const ativos = FILTROS.filter((f) => filtros[f]);

  const [query, setQuery] = useState(q);
  // Quando o endereço muda por fora (voltar do navegador, link da home), o campo acompanha.
  // Se a mudança veio da própria digitação, o campo fica como está (com o espaço do fim, por exemplo).
  const [qAnterior, setQAnterior] = useState(q);
  if (q !== qAnterior) {
    setQAnterior(q);
    if (termoBusca(query) !== q) setQuery(q);
  }

  // Parâmetros da API a partir do endereço: ?q=… vira o filtro "nome"
  const paramsApi = useMemo(() => {
    const p = new URLSearchParams();
    if (q.length >= 2) p.set("nome", q);
    for (const f of FILTROS) if (filtros[f]) p.set(f, filtros[f]);
    return p;
  }, [q, filtros]);
  const chave = paramsApi.toString();

  const [resultado, setResultado] = useState<{
    chave: string; lista: Politico[]; total: number | null; porCargo: Record<string, number> | null;
    pagina: number; temMais: boolean; erro: boolean;
  } | null>(null);
  const [carregandoMais, setCarregandoMais] = useState(false);
  const [painelAberto, setPainelAberto] = useState(ativos.length > 0);
  const [opcoes, setOpcoes] = useState<{ cargos: OpcaoFiltro[]; partidos: OpcaoFiltro[] }>({ cargos: [], partidos: [] });
  const [municipiosPorUf, setMunicipiosPorUf] = useState<{ uf: string; lista: string[] } | null>(null);
  const pedido = useRef(0);
  const controle = useRef<AbortController | null>(null);

  const carregando = resultado?.chave !== chave;
  // Enquanto a nova lista chega, a anterior continua na tela (sem piscar a cada tecla)
  const atualizando = carregando && !!resultado && !resultado.erro;
  const lista = resultado && (!carregando || atualizando) ? resultado.lista : [];
  const total = resultado && (!carregando || atualizando) ? resultado.total : null;
  const porCargo = resultado && (!carregando || atualizando) ? resultado.porCargo : null;
  const temMais = !carregando && !!resultado?.temMais;
  const erro = !carregando && !!resultado?.erro;
  const municipios = municipiosPorUf?.uf === filtros.estado ? municipiosPorUf.lista : [];

  useEffect(() => {
    fetchOpcoesFiltro().then(setOpcoes).catch(() => {});
  }, []);

  useEffect(() => {
    const uf = filtros.estado;
    if (!uf) return;
    fetchMunicipios(uf)
      .then((m: string[]) => setMunicipiosPorUf({ uf, lista: m }))
      .catch(() => setMunicipiosPorUf({ uf, lista: [] }));
  }, [filtros.estado]);

  // Primeira página e contagem sempre que a busca ou os filtros mudam
  useEffect(() => {
    const meu = ++pedido.current;
    controle.current?.abort();
    const ctl = new AbortController();
    controle.current = ctl;
    const pagina1 = new URLSearchParams(chave);
    pagina1.set("page", "1");
    pagina1.set("per_page", String(POR_PAGINA));
    Promise.all([
      fetchPoliticos(pagina1.toString(), ctl.signal) as Promise<Politico[]>,
      fetchPoliticosTotal(chave, ctl.signal).catch(() => null),
    ])
      .then(([dados, contagem]) => {
        if (meu !== pedido.current) return;
        setResultado({
          chave,
          lista: dados,
          total: contagem?.total ?? null,
          porCargo: contagem?.por_cargo ?? null,
          pagina: 1,
          temMais: contagem ? dados.length < contagem.total : dados.length === POR_PAGINA,
          erro: false,
        });
      })
      .catch(() => {
        if (meu === pedido.current && !ctl.signal.aborted) setResultado({ chave, lista: [], total: null, porCargo: null, pagina: 1, temMais: false, erro: true });
      });
    return () => ctl.abort();
  }, [chave]);

  // Nome de estado no campo ("Bahia") vira o filtro do estado: quem digita isso quer os parlamentares
  // de lá, não vereadores com "Bahia" no nome. ?so_nome=1 desliga a troca (botão do aviso).
  const soNome = searchParams.get("so_nome") === "1";
  const estadoDigitado = !soNome && !filtros.estado ? estadoPorNome(q) : null;
  const veioDoEstado = searchParams.get("de_estado") === "1";
  useEffect(() => {
    if (estadoDigitado) irPara({ q: "", estado: estadoDigitado.uf, de_estado: "1" });
    // eslint-disable-next-line react-hooks/exhaustive-deps -- irPara lê o endereço atual a cada chamada
  }, [estadoDigitado?.uf]);

  // Busca enquanto digita: espera uma pausa curta e atualiza o endereço (?q=…)
  const termo = termoBusca(query);
  useEffect(() => {
    if (termo === q) return;
    const t = setTimeout(() => irPara({ q: termo }), ESPERA_DIGITACAO);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- irPara lê o endereço atual a cada chamada
  }, [termo, q]);

  function verMais() {
    if (!resultado) return;
    const meu = pedido.current;
    const proxima = resultado.pagina + 1;
    const p = new URLSearchParams(chave);
    p.set("page", String(proxima));
    p.set("per_page", String(POR_PAGINA));
    setCarregandoMais(true);
    (fetchPoliticos(p.toString()) as Promise<Politico[]>)
      .then((dados) => {
        if (meu !== pedido.current) return;
        const vistos = new Set(resultado.lista.map((x) => x.id));
        const nova = [...resultado.lista, ...dados.filter((x) => !vistos.has(x.id))];
        setResultado({
          ...resultado,
          lista: nova,
          pagina: proxima,
          temMais: resultado.total !== null ? nova.length < resultado.total : dados.length === POR_PAGINA,
        });
      })
      .catch(() => {})
      .finally(() => setCarregandoMais(false));
  }

  function irPara(mudancas: Partial<Record<Filtro | "q" | "so_nome" | "de_estado", string>>) {
    const p = new URLSearchParams(searchParams.toString());
    // O aviso "mostrando o estado" só vale para a troca que acabou de acontecer
    if (!("de_estado" in mudancas)) p.delete("de_estado");
    if ("q" in mudancas && !("so_nome" in mudancas)) p.delete("so_nome");
    for (const [k, v] of Object.entries(mudancas)) {
      if (v) p.set(k, v);
      else p.delete(k);
    }
    // Município depende do estado
    if ("estado" in mudancas) p.delete("municipio");
    const s = p.toString();
    router.replace(s ? `${pathname}?${s}` : pathname, { scroll: false });
  }

  function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    irPara({ q: termoBusca(query) });
  }

  const opcoesCargo = opcoes.cargos.map((c) => ({ valor: c.valor, rotulo: nomeCargo(c.valor) }));
  const opcoesPartido = [...opcoes.partidos]
    .sort((a, b) => a.valor.localeCompare(b.valor, "pt-BR"))
    .map((p) => ({ valor: p.valor, rotulo: p.valor }));
  const opcoesEstado = ESTADOS.map((e) => ({ valor: e.uf, rotulo: `${e.nome} (${e.uf})` }));
  const opcoesMunicipio = municipios.map((m) => ({ valor: m, rotulo: m }));

  const rotuloAtivo: Record<Filtro, (v: string) => string> = {
    cargo: nomeCargo,
    estado: (v) => ESTADOS.find((e) => e.uf === v)?.nome ?? v,
    partido: (v) => v,
    municipio: (v) => v,
  };

  const filtrando = q.length >= 2 || ativos.length > 0;

  return (
    <>
      <Navbar />
      <main className="mx-auto max-w-5xl px-4 pb-16 pt-8">
        <h1 className="text-[32px] font-extrabold leading-tight tracking-tight text-tinta sm:text-[40px]">
          Buscar parlamentar
        </h1>
        <form onSubmit={handleSearch} role="search" className="mt-4 max-w-xl">
          <label htmlFor="busca-pagina" className="text-sm font-semibold text-tinta">
            Nome
          </label>
          <div className="mt-1.5 flex gap-4">
            <div className="flex min-h-12 min-w-0 flex-1 items-center gap-2 rounded-lg border-[1.5px] border-tinta bg-folha px-3 focus-within:shadow-[0_0_0_2px_var(--folha),0_0_0_4px_var(--tinta),0_0_0_8px_var(--marca-texto)]">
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

        <div className="mt-4 flex flex-wrap items-center gap-2">
          <button
            type="button"
            aria-expanded={painelAberto}
            aria-controls="painel-filtros"
            onClick={() => setPainelAberto((v) => !v)}
            className="inline-flex min-h-11 items-center gap-2 rounded-lg border-[1.5px] border-tinta bg-folha px-4 text-sm font-semibold text-tinta hover:bg-grafite-claro"
          >
            <SlidersHorizontal aria-hidden className="size-4" />
            Filtros
            {ativos.length > 0 && (
              <span className="num inline-flex min-w-5 items-center justify-center rounded-full bg-tinta px-1.5 text-xs text-folha">
                {ativos.length}
              </span>
            )}
          </button>
          {ativos.map((f) => (
            <button
              key={f}
              type="button"
              onClick={() => irPara({ [f]: "" })}
              aria-label={`Tirar o filtro ${rotuloAtivo[f](filtros[f])}`}
              className="inline-flex min-h-9 items-center gap-1.5 rounded-full bg-grafite-claro px-3 text-[13px] font-semibold text-tinta hover:bg-filete"
            >
              {rotuloAtivo[f](filtros[f])}
              <X aria-hidden className="size-3.5" strokeWidth={2.5} />
            </button>
          ))}
          {ativos.length > 1 && (
            <button
              type="button"
              onClick={() => irPara({ cargo: "", estado: "", partido: "", municipio: "" })}
              className="min-h-9 px-2 text-[13px] font-semibold text-azul-doc underline-offset-4 hover:underline"
            >
              Limpar filtros
            </button>
          )}
        </div>

        {painelAberto && (
          <section
            id="painel-filtros"
            aria-label="Filtros avançados"
            className="mt-3 grid gap-4 rounded-xl border border-filete bg-folha p-4 sm:grid-cols-2 lg:grid-cols-4"
          >
            <CampoFiltro id="f-cargo" rotulo="Cargo" valor={filtros.cargo} opcoes={opcoesCargo} onChange={(v) => irPara({ cargo: v })} />
            <CampoFiltro id="f-estado" rotulo="Estado" valor={filtros.estado} opcoes={opcoesEstado} onChange={(v) => irPara({ estado: v })} />
            <CampoFiltro id="f-partido" rotulo="Partido" valor={filtros.partido} opcoes={opcoesPartido} onChange={(v) => irPara({ partido: v })} />
            <CampoFiltro
              id="f-municipio"
              rotulo="Município"
              valor={filtros.municipio}
              opcoes={opcoesMunicipio}
              onChange={(v) => irPara({ municipio: v })}
              desabilitado={!filtros.estado || municipios.length === 0}
              dica={!filtros.estado ? "Escolha um estado" : "Sem vereadores"}
            />
          </section>
        )}

        {veioDoEstado && filtros.estado && (
          <div role="status" className="mt-4 flex flex-wrap items-center gap-x-3 gap-y-2 rounded-lg border border-filete bg-folha px-4 py-3 text-sm text-tinta">
            <MapPin aria-hidden className="size-4 shrink-0 text-tinta-2" />
            <span className="min-w-[14rem] flex-1">
              Mostrando quem representa <strong>{ESTADOS.find((e) => e.uf === filtros.estado)?.nome}</strong>: senadores e deputados primeiro.
            </span>
            <button
              type="button"
              onClick={() =>
                irPara({ q: ESTADOS.find((e) => e.uf === filtros.estado)?.nome ?? "", estado: "", so_nome: "1" })
              }
              className="font-semibold text-azul-doc underline-offset-2 hover:underline"
            >
              Buscar “{ESTADOS.find((e) => e.uf === filtros.estado)?.nome}” no nome
            </button>
          </div>
        )}

        <section aria-live="polite" aria-busy={carregando} className="mt-6">
          {carregando && !atualizando ? (
            <ListaCarregando />
          ) : erro ? (
            <EmptyState
              icon={SearchX}
              title="A lista não carregou"
              description="Pode ser uma falha passageira. Tente de novo em alguns segundos."
            />
          ) : lista.length === 0 ? (
            <EmptyState
              icon={SearchX}
              title={q.length >= 2 ? "Ninguém com esse nome" : "Ninguém com esses filtros"}
              description={
                q.length >= 2
                  ? `Não encontramos "${q}"${ativos.length ? " com esses filtros" : ""}. Confira a grafia, tente só o sobrenome ou tire um filtro.`
                  : "Tire um dos filtros para ver mais parlamentares."
              }
            />
          ) : (
            <>
              <p className="mb-3 text-sm text-tinta-2">
                {total !== null && porCargo && filtros.estado && !filtros.cargo && q.length < 2 ? (
                  // Por estado, quem representa o estado no Congresso vem separado dos vereadores
                  <ContagemPorCargo porCargo={porCargo} />
                ) : total !== null ? (
                  <>
                    <span className="num font-semibold text-tinta">{numero.format(total)}</span>{" "}
                    {total === 1 ? "parlamentar" : "parlamentares"}
                  </>
                ) : (
                  "Parlamentares"
                )}
                {q.length >= 2 && <> com “{q}” no nome</>}
                {!filtros.cargo && ", senadores e deputados primeiro"}
                {!filtrando && ", em ordem alfabética"}
              </p>
              <ul className={`overflow-hidden rounded-xl border border-filete bg-folha transition-opacity ${atualizando ? "opacity-60" : ""}`}>
                {lista.map((p) => (
                  <LinhaPolitico key={p.id} p={p} />
                ))}
              </ul>
              {(temMais || total !== null) && (
                <div className="mt-4 flex flex-col items-center gap-2">
                  {total !== null && (
                    <p className="text-[13px] text-tinta-2">
                      Mostrando <span className="num text-tinta">{numero.format(lista.length)}</span> de{" "}
                      <span className="num text-tinta">{numero.format(total)}</span>
                    </p>
                  )}
                  {temMais && (
                    <button
                      type="button"
                      onClick={verMais}
                      disabled={carregandoMais}
                      className="min-h-11 w-full rounded-lg border-[1.5px] border-tinta bg-folha px-5 text-[15px] font-semibold text-tinta hover:bg-grafite-claro disabled:opacity-70 sm:w-auto"
                    >
                      {carregandoMais ? "Carregando…" : "Ver mais"}
                    </button>
                  )}
                </div>
              )}
            </>
          )}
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
        <main className="mx-auto max-w-5xl px-4 pt-8">
          <ListaCarregando />
        </main>
      }
    >
      <BuscaContent />
    </Suspense>
  );
}
