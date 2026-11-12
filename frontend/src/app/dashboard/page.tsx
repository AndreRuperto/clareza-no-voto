"use client";

import { useEffect, useState, useCallback } from "react";
import { DollarSign, UserX } from "lucide-react";
import { Filters } from "@/components/filters";
import { RankingCard } from "@/components/ranking-card";
import { RankingTable } from "@/components/ranking-table";
import { SkeletonCard, SkeletonTable } from "@/components/skeleton";
import { fetchRankingExtra, fetchRankingGastos, fetchRankingPresenca, type RankingExtra } from "@/lib/api";

interface RankingItem {
  id: number;
  nome: string;
  partido: string;
  estado: string;
  total_gastos?: number;
  percentual?: number;
  foto_url?: string;
  [key: string]: unknown;
}

type Aba = "gastos" | "presenca" | RankingExtra;

const ABAS: { chave: Aba; rotulo: string }[] = [
  { chave: "gastos", rotulo: "Gastos" },
  { chave: "presenca", rotulo: "Presença" },
  { chave: "fidelidade", rotulo: "Fidelidade partidária" },
  { chave: "emendas", rotulo: "Emendas" },
  { chave: "processos", rotulo: "Processos" },
  { chave: "financiamento", rotulo: "Campanha" },
];

const reais = (v: unknown) =>
  `R$ ${Number(v).toLocaleString("pt-BR", { minimumFractionDigits: 0, maximumFractionDigits: 0 })}`;
const porcento = (v: unknown) => `${Number(v).toLocaleString("pt-BR", { maximumFractionDigits: 1 })}%`;
const inteiro = (n: unknown) => Number(n || 0).toLocaleString("pt-BR");

/** Texto explicativo e configuração da tabela de cada aba extra. */
const EXTRAS: Record<RankingExtra, {
  nota: string;
  valueKey: string;
  valueLabel: string;
  barLabel: string;
  maxValue?: number;
  formatValue: (v: unknown) => string;
  formatDetail: (item: RankingItem) => string | null;
}> = {
  fidelidade: {
    nota: "Quanto o deputado vota igual à orientação do partido ou da federação dele, contando só votos Sim e Não. "
      + "Orientações de blocos não entram, porque a Câmara publica o nome do bloco abreviado. "
      + "Só Câmara: o Senado não publica orientações. Quem tem menos de 10 votos comparáveis fica de fora.",
    valueKey: "fidelidade",
    valueLabel: "Fidelidade",
    barLabel: "Votos iguais à orientação do partido",
    maxValue: 100,
    formatValue: porcento,
    formatDetail: (i) => `${inteiro(i.votos_iguais)} de ${inteiro(i.votos_comparaveis)} votos`,
  },
  emendas: {
    nota: "Valor das emendas parlamentares indicadas desde 2023 (custeio e investimento), segundo o TransfereGov. "
      + "Indicar emendas faz parte do mandato: o valor mostra o volume, não uma irregularidade.",
    valueKey: "total_emendas",
    valueLabel: "Valor indicado",
    barLabel: "Comparado ao maior valor da lista",
    formatValue: reais,
    formatDetail: (i) => `${inteiro(i.qtd_emendas)} ${Number(i.qtd_emendas) === 1 ? "emenda" : "emendas"}`,
  },
  processos: {
    nota: "Processos encontrados no DataJud (STJ, TSE, TRF1 e TRF3) pela busca do nome do parlamentar. "
      + "Ter processo não significa condenação, e a busca por nome pode incluir homônimos.",
    valueKey: "total_processos",
    valueLabel: "Processos",
    barLabel: "Comparado a quem tem mais processos",
    formatValue: inteiro,
    formatDetail: (i) => `em ${inteiro(i.tribunais)} ${Number(i.tribunais) === 1 ? "tribunal" : "tribunais"}`,
  },
  financiamento: {
    nota: "Receita declarada ao TSE na campanha mais recente de cada parlamentar (2022 para deputados; "
      + "2018 ou 2022 para senadores). O TSE não detalha nesta fonte quanto veio de fundos públicos.",
    valueKey: "total_receitas",
    valueLabel: "Receita da campanha",
    barLabel: "Comparado à maior receita da lista",
    formatValue: reais,
    formatDetail: (i) => i.total_despesas != null
      ? `Eleição de ${i.ano_eleicao}\nDespesas: ${reais(i.total_despesas)}`
      : `Eleição de ${i.ano_eleicao}`,
  },
};

export default function DashboardPage() {
  const [estado, setEstado] = useState("all");
  const [partido, setPartido] = useState("all");
  const [casa, setCasa] = useState("all");
  const [cargo, setCargo] = useState("all");
  const [nome, setNome] = useState("");
  const [gastosData, setGastosData] = useState<RankingItem[]>([]);
  const [presencaData, setPresencaData] = useState<RankingItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState<Aba>("gastos");
  // Abas extras carregam só quando abertas; a chave inclui os filtros
  const [extras, setExtras] = useState<Record<string, RankingItem[] | "erro">>({});

  const buildParams = useCallback(() => {
    const params = new URLSearchParams();
    if (estado !== "all") params.set("uf", estado);
    if (partido !== "all") params.set("partido", partido);
    if (casa !== "all") params.set("casa", casa);
    if (cargo !== "all") params.set("cargo", cargo);
    if (nome.trim()) params.set("nome", nome.trim());
    params.set("limit", "1000");
    return params.toString();
  }, [estado, partido, casa, cargo, nome]);

  useEffect(() => {
    setLoading(true);
    const qs = buildParams();
    Promise.all([
      fetchRankingGastos(qs).catch(() => []),
      fetchRankingPresenca(qs).catch(() => []),
    ]).then(([gastos, presenca]) => {
      setGastosData(gastos);
      setPresencaData(presenca);
      setLoading(false);
    });
  }, [buildParams]);

  const chaveExtra = tab !== "gastos" && tab !== "presenca" ? `${tab}|${buildParams()}` : null;
  useEffect(() => {
    if (!chaveExtra || extras[chaveExtra]) return;
    const [tipo, qs] = chaveExtra.split("|") as [RankingExtra, string];
    let ativo = true;
    fetchRankingExtra(tipo, qs)
      .then((dados) => ativo && setExtras((e) => ({ ...e, [chaveExtra]: dados })))
      .catch(() => ativo && setExtras((e) => ({ ...e, [chaveExtra]: "erro" })));
    return () => { ativo = false; };
  }, [chaveExtra, extras]);

  const topGastador = gastosData.length > 0 ? gastosData[0] : null;
  const maisFaltoso =
    presencaData.length > 0
      ? [...presencaData].sort(
          (a, b) => (a.percentual ?? 100) - (b.percentual ?? 100)
        )[0]
      : null;
  const totalPoliticos = Math.max(gastosData.length, presencaData.length);

  return (
    <>
      <main className="max-w-5xl mx-auto py-8 px-4">
        {/* Page header */}
        <div className="animate-fade-in mb-8">
          <h1 className="text-3xl font-bold text-foreground tracking-tight">
            Painel de Transparência
          </h1>
          <p className="text-muted-foreground mt-1">
            Acompanhe gastos, presença e atividade dos parlamentares brasileiros
          </p>
        </div>

        {/* KPI Cards */}
        <section className="animate-fade-in">
          {loading ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-8">
              <SkeletonCard />
              <SkeletonCard />
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-8">
              <RankingCard
                icon={DollarSign}
                title="Maior Gastador"
                value={
                  topGastador
                    ? `R$ ${(topGastador.total_gastos ?? 0).toLocaleString("pt-BR", {
                        minimumFractionDigits: 2,
                      })}`
                    : "-"
                }
                subtitle={
                  topGastador
                    ? `${topGastador.nome} (${topGastador.partido})`
                    : "Sem dados"
                }
                color="text-civic-red"
              />
              <RankingCard
                icon={UserX}
                title="Mais Faltoso"
                value={
                  maisFaltoso ? `${maisFaltoso.percentual ?? 0}%` : "-"
                }
                subtitle={
                  maisFaltoso
                    ? `${maisFaltoso.nome} (${maisFaltoso.partido})`
                    : "Sem dados"
                }
                color="text-civic-amber"
              />
            </div>
          )}
        </section>

        {/* Filters */}
        <section className="animate-fade-in mb-6">
          {!loading && totalPoliticos > 0 && (
            <p className="text-sm text-muted-foreground mb-3">
              <span className="font-semibold text-foreground tabular-nums">{totalPoliticos}</span> políticos encontrados
            </p>
          )}
          <Filters
            estado={estado}
            partido={partido}
            casa={casa}
            cargo={cargo}
            nome={nome}
            onEstadoChange={(v) => setEstado(v || "all")}
            onPartidoChange={(v) => setPartido(v || "all")}
            onCasaChange={(v) => setCasa(v || "all")}
            onCargoChange={(v) => setCargo(v || "all")}
            onNomeChange={setNome}
          />
        </section>

        {/* Tabs */}
        <section className="animate-fade-in">
          <div role="tablist" aria-label="Rankings" className="-mx-4 flex overflow-x-auto border-b border-border px-4 sm:mx-0 sm:px-0">
            {ABAS.map(({ chave, rotulo }) => (
              <button
                key={chave}
                type="button"
                role="tab"
                aria-selected={tab === chave}
                onClick={() => setTab(chave)}
                className={`relative min-h-11 shrink-0 whitespace-nowrap px-4 py-2.5 text-sm font-medium transition-colors sm:px-5 ${
                  tab === chave ? "text-civic-blue" : "text-muted-foreground hover:text-foreground"
                }`}
              >
                {rotulo}
                {tab === chave && (
                  <span className="absolute bottom-0 left-0 right-0 h-0.5 rounded-t bg-civic-blue" />
                )}
              </button>
            ))}
          </div>

          <div className="mt-4">
            {loading ? (
              <SkeletonTable />
            ) : chaveExtra ? (
              (() => {
                const cfg = EXTRAS[tab as RankingExtra];
                const dados = extras[chaveExtra];
                return (
                  <>
                    <p className="mb-3 max-w-prose text-sm text-muted-foreground">{cfg.nota}</p>
                    {dados === undefined ? (
                      <SkeletonTable />
                    ) : dados === "erro" ? (
                      <p className="py-12 text-center text-muted-foreground">
                        Não foi possível carregar este ranking agora. Tente de novo em alguns minutos.
                      </p>
                    ) : (
                      <RankingTable
                        data={dados}
                        valueKey={cfg.valueKey}
                        valueLabel={cfg.valueLabel}
                        barLabel={cfg.barLabel}
                        maxValue={cfg.maxValue}
                        formatValue={cfg.formatValue}
                        formatDetail={cfg.formatDetail}
                      />
                    )}
                  </>
                );
              })()
            ) : tab === "gastos" ? (
              <>
              <p className="mb-3 text-sm text-muted-foreground">
                Soma da cota parlamentar registrada desde 2023. Senadores e deputados têm cotas diferentes,
                que também variam por estado.
              </p>
              <RankingTable
                data={gastosData}
                valueKey="total_gastos"
                valueLabel="Total gasto"
                barLabel="Comparado ao maior gasto da lista"
                formatValue={(v) =>
                  `R$ ${Number(v).toLocaleString("pt-BR", {
                    minimumFractionDigits: 2,
                    maximumFractionDigits: 2,
                  })}`
                }
              />
              </>
            ) : (
              <RankingTable
                data={presencaData}
                valueKey="percentual"
                valueLabel="Presença"
                barLabel="Sessões com presença"
                maxValue={100}
                formatValue={(v) => `${Number(v).toLocaleString("pt-BR", { maximumFractionDigits: 1 })}%`}
                formatDetail={(item) => {
                  const total = Number(item.total_sessoes) || 0;
                  if (!total) return null;
                  const presentes = Number(item.presencas) || 0;
                  const justificadas = Number(item.faltas_justificadas) || 0;
                  const sessoes = `${presentes.toLocaleString("pt-BR")} de ${total.toLocaleString("pt-BR")} sessões`;
                  return justificadas
                    ? `${sessoes}\n${justificadas} ${justificadas === 1 ? "falta justificada" : "faltas justificadas"}`
                    : sessoes;
                }}
              />
            )}
          </div>
        </section>

      </main>
    </>
  );
}
