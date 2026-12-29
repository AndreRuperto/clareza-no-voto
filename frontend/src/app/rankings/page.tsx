"use client";

import { Suspense, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { FileText } from "lucide-react";
import { Navbar } from "@/components/navbar";
import { ForaDoRanking } from "@/components/fora-do-ranking";
import { Footer } from "@/components/footer";
import { ESTADOS, Filters } from "@/components/filters";
import { RankingTable, type RankingItem, type Vista } from "@/components/ranking-table";
import { SkeletonTable } from "@/components/skeleton";
import { fetchRankingExtra, fetchRankingGastos, fetchRankingPresenca, type RankingExtra } from "@/lib/api";

type Aba = "gastos" | "presenca" | RankingExtra;

const reais = (v: unknown) =>
  `R$ ${Number(v).toLocaleString("pt-BR", { minimumFractionDigits: 0, maximumFractionDigits: 0 })}`;
const porcento = (v: unknown) => `${Number(v).toLocaleString("pt-BR", { maximumFractionDigits: 1 })}%`;
const inteiro = (n: unknown) => Number(n || 0).toLocaleString("pt-BR");

/** Cada aba: título, como ler e a configuração da tabela. */
const ABAS: Record<Aba, {
  rotulo: string;
  titulo: string;
  nota: string;
  fonte: string;
  valueKey: string;
  valueLabel: string;
  maxValue?: number;
  formatValue: (v: unknown) => string;
  formatDetail?: (item: RankingItem) => string | null;
}> = {
  gastos: {
    rotulo: "Gastos",
    titulo: "Gastos da cota",
    nota: "Soma da cota parlamentar registrada desde 2023. Senadores e deputados têm cotas diferentes, "
      + "e a cota também varia por estado (passagem custa mais para quem mora longe).",
    fonte: "Câmara dos Deputados e Senado Federal, dados abertos da cota parlamentar",
    valueKey: "total_gastos",
    valueLabel: "Total gasto",
    formatValue: reais,
  },
  presenca: {
    rotulo: "Presença",
    titulo: "Presença em plenário",
    nota: "Sessões deliberativas do plenário em que o parlamentar registrou presença, sobre o total de sessões. "
      + "As faltas justificadas só aparecem separadas no Senado: a fonte da Câmara que usamos não informa o motivo da falta.",
    fonte: "Câmara dos Deputados e Senado Federal, dados abertos de presença",
    valueKey: "percentual",
    valueLabel: "Presença",
    maxValue: 100,
    formatValue: porcento,
    formatDetail: (item) => {
      const total = Number(item.total_sessoes) || 0;
      if (!total) return null;
      const presentes = Number(item.presencas) || 0;
      const justificadas = Number(item.faltas_justificadas) || 0;
      const sessoes = `${inteiro(presentes)} de ${inteiro(total)} sessões`;
      return justificadas
        ? `${sessoes}\n${justificadas} ${justificadas === 1 ? "falta justificada" : "faltas justificadas"}`
        : sessoes;
    },
  },
  fidelidade: {
    rotulo: "Fidelidade",
    titulo: "Fidelidade ao partido",
    nota: "Quanto o deputado vota igual à orientação do partido ou da federação, contando só votos Sim e Não. "
      + "Orientações de blocos não entram, porque a Câmara publica o nome do bloco abreviado. "
      + "O cálculo usa o partido atual do deputado. Para quem trocou de partido, o número sai distorcido: "
      + "os votos dados no partido antigo são comparados com a orientação do partido de hoje. "
      + "Só Câmara: o Senado não publica orientações. Quem tem menos de 10 votos comparáveis fica de fora.",
    fonte: "Câmara dos Deputados, votações nominais e orientações de bancada",
    valueKey: "fidelidade",
    valueLabel: "Fidelidade",
    maxValue: 100,
    formatValue: porcento,
    formatDetail: (i) => `${inteiro(i.votos_iguais)} de ${inteiro(i.votos_comparaveis)} votos`,
  },
  emendas: {
    rotulo: "Emendas",
    titulo: "Emendas Pix (transferências especiais)",
    nota: "Valor dos planos de transferências especiais (as emendas Pix) cadastrados desde 2023, custeio e investimento. "
      + "É o valor planejado: o pagamento não é apurado neste indicador, e as outras modalidades de emenda não entram. "
      + "Indicar emendas faz parte do mandato: o valor mostra o volume, não uma irregularidade.",
    fonte: "TransfereGov",
    valueKey: "total_emendas",
    valueLabel: "Valor dos planos",
    formatValue: reais,
    formatDetail: (i) => `${inteiro(i.qtd_emendas)} ${Number(i.qtd_emendas) === 1 ? "emenda" : "emendas"}`,
  },
  processos: {
    rotulo: "Processos",
    titulo: "Processos judiciais",
    nota: "Processos no STJ, TSE, TRF1 e TRF3 em que a fonte confirma, pelo documento, que a parte é o parlamentar. "
      + "A busca só pelo nome trazia homônimos e foi deixada de lado; como a base pública do DataJud não informa as partes, "
      + "a lista pode ficar vazia. Ter processo não significa condenação.",
    fonte: "DataJud (CNJ)",
    valueKey: "total_processos",
    valueLabel: "Processos",
    formatValue: inteiro,
    formatDetail: (i) => `em ${inteiro(i.tribunais)} ${Number(i.tribunais) === 1 ? "tribunal" : "tribunais"}`,
  },
  financiamento: {
    rotulo: "Campanha",
    titulo: "Receita de campanha",
    nota: "Receita declarada na campanha mais recente de cada parlamentar (2022 para deputados; "
      + "2018 ou 2022 para senadores). O TSE não detalha nesta fonte quanto veio de fundos públicos.",
    fonte: "TSE, prestação de contas eleitorais",
    valueKey: "total_receitas",
    valueLabel: "Receita",
    formatValue: reais,
    formatDetail: (i) => i.total_despesas != null
      ? `Eleição de ${i.ano_eleicao}\nDespesas: ${reais(i.total_despesas)}`
      : `Eleição de ${i.ano_eleicao}`,
  },
};

const ORDEM: Aba[] = ["gastos", "presenca", "fidelidade", "emendas", "processos", "financiamento"];
const ehAba = (v: string | null): v is Aba => !!v && (ORDEM as string[]).includes(v);

/** Ordem da tabela no endereço (?ordem=…); sem ela, do maior para o menor. */
const ORDENS: Record<string, Pick<Vista, "ordem" | "dir">> = {
  menor: { ordem: "value", dir: "asc" },
  nome: { ordem: "nome", dir: "asc" },
  "nome-desc": { ordem: "nome", dir: "desc" },
};
const MAIOR_PRIMEIRO: Pick<Vista, "ordem" | "dir"> = { ordem: "value", dir: "desc" };
/** Espera depois da última tecla antes de buscar. */
const ESPERA_DIGITACAO = 300;

type Parametro = "estado" | "partido" | "cargo" | "nome" | "ordem" | "pagina";

function lerVista(params: URLSearchParams): Vista {
  const pagina = Number(params.get("pagina"));
  return {
    ...(ORDENS[params.get("ordem") ?? ""] ?? MAIOR_PRIMEIRO),
    pagina: Number.isInteger(pagina) && pagina > 0 ? pagina : 1,
  };
}

function Rankings() {
  const params = useSearchParams();
  const pathname = usePathname();
  const router = useRouter();
  const abaUrl = params.get("aba");
  const tab: Aba = ehAba(abaUrl) ? abaUrl : "gastos";
  const cfg = ABAS[tab];

  // O endereço é a única fonte dos filtros. Valor que os seletores não oferecem é ignorado, em vez de a
  // tela mostrar uma lista vazia sem explicação
  const estadoUrl = params.get("estado")?.toUpperCase() ?? "";
  const estado = ESTADOS.includes(estadoUrl) ? estadoUrl : "all";
  const partido = params.get("partido") || "all";
  const cargoUrl = params.get("cargo") ?? "";
  const cargo = ["deputado", "senador"].includes(cargoUrl) ? cargoUrl : "all";
  const nomeUrl = (params.get("nome") ?? "").trim();
  const vista = useMemo(() => lerVista(new URLSearchParams(params.toString())), [params]);

  const [nome, setNome] = useState(nomeUrl);
  // O endereço mudou por fora (voltar do navegador): o campo acompanha. Se veio da digitação, fica como está
  const [nomeAnterior, setNomeAnterior] = useState(nomeUrl);
  if (nomeUrl !== nomeAnterior) {
    setNomeAnterior(nomeUrl);
    if (nome.trim() !== nomeUrl) setNome(nomeUrl);
  }
  // Cada ranking carrega só quando aberto; a chave inclui os filtros
  const [dados, setDados] = useState<Record<string, RankingItem[] | "erro">>({});

  const paramsApi = new URLSearchParams();
  if (estado !== "all") paramsApi.set("uf", estado);
  if (partido !== "all") paramsApi.set("partido", partido);
  if (cargo !== "all") paramsApi.set("cargo", cargo);
  if (nomeUrl) paramsApi.set("nome", nomeUrl);
  paramsApi.set("limit", "1000");

  const chave = `${tab}|${paramsApi.toString()}`;
  useEffect(() => {
    if (dados[chave]) return;
    const [tipo, qs] = chave.split("|") as [Aba, string];
    const busca =
      tipo === "gastos" ? fetchRankingGastos(qs)
      : tipo === "presenca" ? fetchRankingPresenca(qs)
      : fetchRankingExtra(tipo, qs);
    let ativo = true;
    busca
      .then((r: RankingItem[]) => ativo && setDados((d) => ({ ...d, [chave]: r })))
      .catch(() => ativo && setDados((d) => ({ ...d, [chave]: "erro" })));
    return () => { ativo = false; };
  }, [chave, dados]);

  const lista = dados[chave];

  function irPara(mudancas: Partial<Record<Parametro, string | null>>) {
    const p = new URLSearchParams(params.toString());
    // Filtro novo é lista nova: volta para a página 1
    p.delete("pagina");
    // O nome ainda na espera da digitação vai junto, senão a troca de outro filtro o apagaria
    for (const [k, v] of Object.entries({ nome: nome.trim(), ...mudancas })) {
      if (v && v !== "all") p.set(k, v);
      else p.delete(k);
    }
    const s = p.toString();
    router.replace(s ? `${pathname}?${s}` : pathname, { scroll: false });
  }

  function mudarVista(v: Vista) {
    const ordem = Object.keys(ORDENS).find((o) => ORDENS[o].ordem === v.ordem && ORDENS[o].dir === v.dir);
    irPara({ ordem: ordem ?? null, pagina: v.pagina > 1 ? String(v.pagina) : null });
  }

  const nomeDigitado = nome.trim();
  useEffect(() => {
    if (nomeDigitado === nomeUrl) return;
    const t = setTimeout(() => irPara({ nome: nomeDigitado }), ESPERA_DIGITACAO);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- irPara lê o endereço atual a cada chamada
  }, [nomeDigitado, nomeUrl]);

  // Trocar de ranking mantém os filtros; a página e a ordem são da lista anterior
  function hrefAba(a: Aba) {
    const p = new URLSearchParams(params.toString());
    p.delete("pagina");
    p.delete("ordem");
    if (a === "gastos") p.delete("aba"); else p.set("aba", a);
    const qs = p.toString();
    return qs ? `${pathname}?${qs}` : pathname;
  }

  return (
    <main className="mx-auto max-w-5xl px-4 pb-16 pt-8">
      <h1 className="text-[32px] font-extrabold leading-[1.05] tracking-tight text-tinta sm:text-[40px]">
        {cfg.titulo}
      </h1>
      <p className="mt-2 max-w-prose text-base text-tinta-2">
        Deputados federais e senadores, comparados entre si. Escolha o ranking e filtre por estado ou partido.
      </p>

      <nav aria-label="Rankings" className="-mx-4 mt-6 flex overflow-x-auto border-b border-filete px-2 sm:mx-0 sm:px-0">
        {ORDEM.map((a) => (
          <Link
            key={a}
            href={hrefAba(a)}
            replace
            scroll={false}
            aria-current={tab === a ? "page" : undefined}
            className={`relative inline-flex min-h-11 shrink-0 items-center whitespace-nowrap px-3 text-[15px] sm:px-4 ${
              tab === a ? "font-bold text-tinta" : "font-medium text-tinta-2 hover:text-tinta"
            }`}
          >
            {ABAS[a].rotulo}
            {tab === a && <span aria-hidden className="absolute inset-x-2 bottom-0 h-[3px] rounded-t bg-tinta sm:inset-x-3" />}
          </Link>
        ))}
      </nav>

      <section aria-label="Filtros" className="mt-5">
        <Filters
          estado={estado}
          partido={partido}
          cargo={cargo}
          nome={nome}
          onEstadoChange={(v) => irPara({ estado: v })}
          onPartidoChange={(v) => irPara({ partido: v })}
          onCargoChange={(v) => irPara({ cargo: v })}
          onNomeChange={setNome}
          onLimpar={() => {
            setNome("");
            irPara({ estado: null, partido: null, cargo: null, nome: null });
          }}
        />
      </section>

      <aside className="mt-5 flex gap-3 rounded-xl border border-filete bg-folha px-4 py-3.5">
        <FileText aria-hidden className="mt-0.5 size-5 shrink-0 text-tinta" strokeWidth={1.75} />
        <div>
          <p className="text-sm font-semibold text-tinta">Como ler este ranking</p>
          <p className="mt-0.5 max-w-prose text-sm leading-relaxed text-tinta-2">
            {cfg.nota} O traço <span className="font-semibold text-tijolo">tijolo</span> na barra marca a mediana da lista.
          </p>
        </div>
      </aside>

      <ForaDoRanking consulta={chave} lista={lista} valueKey={cfg.valueKey} />

      <section aria-live="polite" className="mt-5">
        {lista === undefined ? (
          <SkeletonTable />
        ) : lista === "erro" ? (
          <p className="py-12 text-center text-tinta-2">
            Não foi possível carregar este ranking agora. Tente de novo em alguns minutos.
          </p>
        ) : (
          <RankingTable
            key={tab}
            data={lista}
            valueKey={cfg.valueKey}
            valueLabel={cfg.valueLabel}
            maxValue={cfg.maxValue}
            formatValue={cfg.formatValue}
            formatDetail={cfg.formatDetail}
            fonte={cfg.fonte}
            vista={vista}
            onVistaChange={mudarVista}
          />
        )}
      </section>
    </main>
  );
}

export default function RankingsPage() {
  return (
    <>
      <Navbar />
      <Suspense fallback={<main className="mx-auto max-w-5xl px-4 pt-8"><SkeletonTable /></main>}>
        <Rankings />
      </Suspense>
      <Footer />
    </>
  );
}
