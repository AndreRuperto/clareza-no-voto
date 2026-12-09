"use client";

import { useEffect, useState } from "react";
import { EmptyState } from "@/components/empty-state";
import { fetchIndicadores, fetchRedesSociais, fetchEmendas } from "@/lib/api";
import { consultar } from "@/lib/consulta";
import { FalhaConsulta, AvisoFontePendente } from "@/components/falha-consulta";
import { TrendingUp, TrendingDown, Minus, ArrowUpRight, ArrowDownRight, Landmark, Ban, Check } from "lucide-react";
import { FaInstagram, FaXTwitter, FaYoutube, FaTiktok } from "react-icons/fa6";
import type { IconType } from "react-icons";

interface RedeSocial {
  id: number;
  plataforma: string;
  username: string | null;
  seguidores: number | null;
  engajamento_medio: number | null;
  data_atualizacao: string | null;
}

const PLATFORM_CONFIG: Record<string, { label: string; color: string; bg: string; Icon: IconType }> = {
  instagram: { label: "Instagram", color: "#fff", bg: "linear-gradient(135deg, #f09433, #e6683c, #dc2743, #cc2366, #bc1888)", Icon: FaInstagram },
  twitter: { label: "X (Twitter)", color: "#fff", bg: "#000000", Icon: FaXTwitter },
  youtube: { label: "YouTube", color: "#fff", bg: "#FF0000", Icon: FaYoutube },
  tiktok: { label: "TikTok", color: "#fff", bg: "#010101", Icon: FaTiktok },
};

/** "a", "a e b", "a, b e c" */
function juntar(itens: string[]): string {
  return itens.length <= 1 ? itens.join("") : `${itens.slice(0, -1).join(", ")} e ${itens[itens.length - 1]}`;
}

function formatFollowers(n: number): string {
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(1).replace(".", ",")}M`;
  if (n >= 1_000) return `${(n / 1_000).toFixed(0)}k`;
  return n.toLocaleString("pt-BR");
}

interface Indicador {
  id: number;
  nome: string;
  valor: number;
  ano: number;
  uf: string;
  fonte: string | null;
}

interface Emenda {
  id: number;
  politico_id: number;
  ano: number;
  numero_emenda: string;
  situacao: string | null;
  valor_custeio: number | null;
  valor_investimento: number | null;
  valor_total: number | null;
  cnpj_beneficiario: string | null;
  nome_beneficiario: string | null;
  uf_beneficiario: string | null;
  area_politica_publica: string | null;
}

/** "6-Segurança Pública / 181-Policiamento , 12-Educação / 368-…" → ["Segurança Pública", "Educação"]. */
export function funcoesDaArea(area: string | null): string[] {
  if (!area) return [];
  const funcoes = area
    .split(",")
    .map((p) => p.split("/")[0].replace(/^\s*\d+\s*-\s*/, "").trim())
    .filter(Boolean);
  return [...new Set(funcoes)];
}

/** Rótulo legível da área de uma emenda: funções sem os códigos do Orçamento. */
function rotuloArea(area: string | null): string {
  const f = funcoesDaArea(area);
  if (f.length === 0) return "Não informada";
  return f.length <= 2 ? f.join(" e ") : `${f.slice(0, 2).join(", ")} e mais ${f.length - 2}`;
}

/** Situação no Transferegov: "CIENTE" seguiu; "IMPEDIDO…" travou por impedimento técnico. */
function situacaoEmenda(s: string | null): { rotulo: string; travada: boolean } | null {
  if (!s) return null;
  const v = s.toUpperCase();
  if (v.startsWith("IMPEDIDO")) return { rotulo: "Impedida", travada: true };
  if (v === "CIENTE") return { rotulo: "Aceita", travada: false };
  const t = s.replace(/_/g, " ").toLowerCase();
  return { rotulo: t.charAt(0).toUpperCase() + t.slice(1), travada: false };
}

function formatBRL(value: number): string {
  return `R$ ${value.toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

function formatValue(nome: string, valor: number): string {
  const lower = nome.toLowerCase();
  if (lower.includes("pib") || lower.includes("renda") || lower.includes("salario")) {
    return `R$ ${valor.toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  }
  if (lower.includes("taxa") || lower.includes("percentual") || lower.includes("%")) {
    return `${valor.toLocaleString("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 })}%`;
  }
  if (valor >= 1_000_000) {
    return `${(valor / 1_000_000).toLocaleString("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 })}M`;
  }
  if (valor >= 1_000) {
    return `${(valor / 1_000).toLocaleString("pt-BR", { minimumFractionDigits: 0, maximumFractionDigits: 1 })}k`;
  }
  return valor.toLocaleString("pt-BR", { maximumFractionDigits: 2 });
}

function formatFullValue(nome: string, valor: number): string {
  const lower = nome.toLowerCase();
  if (lower.includes("pib") || lower.includes("renda") || lower.includes("salario")) {
    return `R$ ${valor.toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  }
  if (lower.includes("taxa") || lower.includes("percentual") || lower.includes("%")) {
    return `${valor.toLocaleString("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 })}%`;
  }
  return valor.toLocaleString("pt-BR");
}

/* Tiny sparkline SVG */
function Sparkline({ values, color }: { values: number[]; color: string }) {
  if (values.length < 2) return null;
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;
  const w = 120;
  const h = 40;
  const pad = 4;

  const points = values.map((v, i) => {
    const x = pad + (i / (values.length - 1)) * (w - pad * 2);
    const y = h - pad - ((v - min) / range) * (h - pad * 2);
    return `${x},${y}`;
  });

  return (
    <svg width={w} height={h} className="shrink-0">
      {/* Area fill */}
      <defs>
        <linearGradient id={`grad${color}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" style={{ stopColor: `var(${color})`, stopOpacity: 0.2 }} />
          <stop offset="100%" style={{ stopColor: `var(${color})`, stopOpacity: 0 }} />
        </linearGradient>
      </defs>
      <polygon
        points={`${pad},${h - pad} ${points.join(" ")} ${w - pad},${h - pad}`}
        fill={`url(#grad${color})`}
      />
      <polyline
        points={points.join(" ")}
        fill="none"
        style={{ stroke: `var(${color})` }}
        strokeWidth={2}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      {/* Last point dot */}
      {(() => {
        const last = points[points.length - 1].split(",");
        return <circle cx={last[0]} cy={last[1]} r={3} style={{ fill: `var(${color})` }} />;
      })()}
    </svg>
  );
}

function TrendBadge({ current, previous }: { current: number; previous: number }) {
  if (previous === 0) return null;
  const pct = ((current - previous) / Math.abs(previous)) * 100;
  const isUp = pct > 0;
  const isFlat = Math.abs(pct) < 0.5;

  if (isFlat) {
    return (
      <span className="inline-flex items-center gap-0.5 text-[11px] font-medium text-muted-foreground">
        <Minus className="w-3 h-3" />
        estável
      </span>
    );
  }

  return (
    <span
      className={`inline-flex items-center gap-0.5 text-[11px] font-medium ${
        isUp ? "text-azul-doc" : "text-tijolo"
      }`}
    >
      {isUp ? <ArrowUpRight className="w-3 h-3" /> : <ArrowDownRight className="w-3 h-3" />}
      {Math.abs(pct).toFixed(1)}%
    </span>
  );
}

export function TabImpacto({ politicoId }: { politicoId: number }) {
  const [data, setData] = useState<Indicador[]>([]);
  const [redes, setRedes] = useState<RedeSocial[]>([]);
  const [emendas, setEmendas] = useState<Emenda[]>([]);
  // Fontes que não responderam (falha não é ausência)
  const [falhas, setFalhas] = useState<string[]>([]);
  const [tentativa, setTentativa] = useState(0);
  // Carregando enquanto a última resposta não for a deste político (e desta tentativa)
  const chave = `${politicoId}:${tentativa}`;
  const [carregado, setCarregado] = useState<string | null>(null);
  const loading = carregado !== chave;
  const tentarDeNovo = () => setTentativa((t) => t + 1);

  useEffect(() => {
    let ativo = true;
    const atual = `${politicoId}:${tentativa}`;
    Promise.all([
      consultar<Indicador[]>(fetchIndicadores(politicoId)),
      consultar<RedeSocial[]>(fetchRedesSociais(politicoId)),
      consultar<Emenda[]>(fetchEmendas(politicoId)),
    ]).then(([ind, rs, em]) => {
      if (!ativo) return;
      setData(ind.ok ? ind.dados : []);
      setRedes(rs.ok ? rs.dados : []);
      setEmendas(em.ok ? em.dados : []);
      setFalhas([!em.ok && "emendas", !ind.ok && "indicadores do mandato", !rs.ok && "redes sociais"].filter(Boolean) as string[]);
      setCarregado(atual);
    });
    return () => { ativo = false; };
  }, [politicoId, tentativa]);

  if (loading)
    return (
      <div className="py-12 text-center text-muted-foreground animate-pulse-soft">
        Carregando indicadores...
      </div>
    );

  if (falhas.length === 3)
    return (
      <FalhaConsulta
        texto="As emendas, os indicadores e as redes sociais não responderam. Isso não quer dizer que não haja dados."
        onTentar={tentarDeNovo}
      />
    );

  if (falhas.length === 0 && data.length === 0 && redes.length === 0 && emendas.length === 0)
    return (
      <EmptyState
        icon={TrendingUp}
        title="Nenhum indicador disponível"
        description="Ainda não há indicadores de impacto para este político."
      />
    );

  const avisoFalha = falhas.length > 0 && (
    <AvisoFontePendente
      texto={`Não foi possível consultar ${juntar(falhas)} agora. O resto da seção carregou normalmente.`}
      onTentar={tentarDeNovo}
    />
  );

  // Group by indicator name
  const grouped: Record<string, Indicador[]> = {};
  for (const ind of data) {
    if (!grouped[ind.nome]) grouped[ind.nome] = [];
    grouped[ind.nome].push(ind);
  }

  // Sort each group by year asc
  for (const key of Object.keys(grouped)) {
    grouped[key].sort((a, b) => a.ano - b.ano);
  }

  // Tokens da prancha (mudam sozinhos no tema escuro); usados via style, porque atributo SVG não lê var()
  const colors = ["--azul-doc", "--tijolo", "--ameixa", "--tinta", "--grafite"];

  const totalSeguidores = redes.reduce((sum, r) => sum + (r.seguidores || 0), 0);

  // Emendas aggregation
  const emendasTotal = emendas.reduce((sum, e) => sum + (e.valor_total || 0), 0);
  // Uma emenda para várias áreas entra em cada uma pela parte que cabe a ela
  const byArea: Record<string, number> = {};
  for (const e of emendas) {
    const funcoes = funcoesDaArea(e.area_politica_publica);
    const areas = funcoes.length ? funcoes : ["Não informada"];
    for (const area of areas) byArea[area] = (byArea[area] || 0) + (e.valor_total || 0) / areas.length;
  }
  // Plano com mais de uma área: a divisão por área é estimativa do projeto, não dado oficial
  const rateado = emendas.some((e) => funcoesDaArea(e.area_politica_publica).length > 1);
  const travadas = emendas.filter((e) => situacaoEmenda(e.situacao)?.travada);
  const valorTravado = travadas.reduce((sum, e) => sum + (e.valor_total || 0), 0);
  const areaEntries = Object.entries(byArea).sort((a, b) => b[1] - a[1]);
  const maxAreaValue = areaEntries.length > 0 ? areaEntries[0][1] : 1;

  return (
    <div className="space-y-6">
      {avisoFalha}
      {/* Redes Sociais */}
      {redes.length > 0 && (
        <div className="rounded-xl border border-muted/40 bg-card p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-semibold text-foreground">Redes Sociais</h3>
            <span className="text-xs text-muted-foreground">
              Total: <span className="font-semibold text-foreground">{formatFollowers(totalSeguidores)}</span> seguidores
            </span>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            {redes
              .sort((a, b) => (b.seguidores || 0) - (a.seguidores || 0))
              .map((r) => {
                const cfg = PLATFORM_CONFIG[r.plataforma];
                if (!cfg) return null;
                const { Icon } = cfg;
                return (
                  <div
                    key={r.id}
                    className="flex flex-col items-center gap-2 rounded-xl border border-muted/30 p-4 hover:border-muted/60 transition-colors"
                  >
                    <div
                      className="w-11 h-11 rounded-full flex items-center justify-center"
                      style={{ background: cfg.bg }}
                    >
                      <Icon className="w-5 h-5" style={{ color: cfg.color }} />
                    </div>
                    <span className="text-lg font-bold tabular-nums text-foreground">
                      {r.seguidores ? formatFollowers(r.seguidores) : "N/D"}
                    </span>
                    <span className="text-[11px] text-muted-foreground font-medium">
                      {cfg.label}
                    </span>
                  </div>
                );
              })}
          </div>
        </div>
      )}

      {/* Emendas Parlamentares */}
      {emendas.length > 0 && (
        <div className="rounded-xl border border-muted/40 bg-card p-5">
          <div className="flex items-center gap-2 mb-4">
            <div className="w-8 h-8 rounded-lg flex items-center justify-center bg-ameixa-claro">
              <Landmark className="w-4 h-4 text-ameixa" />
            </div>
            <h3 className="text-sm font-semibold text-foreground">Emendas Pix (transferências especiais)</h3>
          </div>

          {/* Summary stats */}
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 mb-5">
            <div className="rounded-lg bg-muted/20 p-3 text-center">
              <span className="block text-lg font-bold tabular-nums text-foreground">{formatBRL(emendasTotal)}</span>
              <span className="text-[11px] text-muted-foreground">Valor dos planos</span>
            </div>
            <div className="rounded-lg bg-muted/20 p-3 text-center">
              <span className="block text-lg font-bold tabular-nums text-foreground">{emendas.length}</span>
              <span className="text-[11px] text-muted-foreground">Planos</span>
            </div>
            <div className="rounded-lg bg-muted/20 p-3 text-center col-span-2 sm:col-span-1">
              <span className="block text-lg font-bold tabular-nums text-foreground">{formatBRL(valorTravado)}</span>
              <span className="text-[11px] text-muted-foreground">
                Impedidos: {travadas.length} {travadas.length === 1 ? "plano" : "planos"}
              </span>
            </div>
          </div>
          <p className="-mt-2 mb-5 text-xs text-muted-foreground">
            Valor planejado nos planos de ação cadastrados no TransfereGov. O pagamento não é apurado neste indicador.
          </p>

          {/* Bar chart by area */}
          {areaEntries.length > 0 && (
            <div className="mb-5">
              <h4 className="text-xs font-semibold text-muted-foreground mb-3 uppercase tracking-wider">
                Por área de política pública
              </h4>
              {rateado && (
                <p className="-mt-1 mb-3 text-xs text-muted-foreground">
                  Rateio estimado: o plano que cita várias áreas foi dividido em partes iguais entre elas, porque a fonte
                  não discrimina o valor por área.
                </p>
              )}
              <div className="space-y-3">
                {areaEntries.slice(0, 8).map(([area, val]) => (
                  <div key={area} className="space-y-1">
                    <div className="flex items-center justify-between text-sm">
                      <span className="text-foreground font-medium truncate mr-3" title={area}>
                        {area}
                      </span>
                      <span className="text-muted-foreground tabular-nums shrink-0">
                        {formatBRL(val)}
                      </span>
                    </div>
                    <div className="h-3 bg-muted/30 rounded-full overflow-hidden">
                      <div
                        className={`h-full rounded-full transition-all duration-700 ease-out ${area === "Não informada" ? "bg-tinta-2" : "bg-azul-doc"}`}
                        style={{ width: `${(val / maxAreaValue) * 100}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Detail table */}
          <div className="rounded-xl border border-muted/40 overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-muted/40 text-left text-muted-foreground text-xs uppercase tracking-wider">
                    <th className="py-3 px-4">Ano</th>
                    <th className="py-3 px-4">Emenda</th>
                    <th className="py-3 px-4">Beneficiário</th>
                    <th className="py-3 px-4">UF</th>
                    <th className="py-3 px-4">Área</th>
                    <th className="py-3 px-4">Situação</th>
                    <th className="py-3 px-4 text-right">Valor do plano</th>
                  </tr>
                </thead>
                <tbody>
                  {emendas
                    .sort((a, b) => b.ano - a.ano || (b.valor_total || 0) - (a.valor_total || 0))
                    .map((e, i) => (
                    <tr
                      key={e.id}
                      className={`border-b border-muted/20 transition-colors hover:bg-muted/10 ${
                        i % 2 === 0 ? "bg-transparent" : "bg-muted/5"
                      }`}
                    >
                      <td className="py-2.5 px-4 tabular-nums text-muted-foreground">{e.ano}</td>
                      <td className="py-2.5 px-4 text-foreground font-medium">{e.numero_emenda}</td>
                      <td className="py-2.5 px-4 text-muted-foreground truncate max-w-[200px]" title={e.nome_beneficiario || "-"}>
                        {e.nome_beneficiario || "-"}
                      </td>
                      <td className="py-2.5 px-4 text-muted-foreground">{e.uf_beneficiario || "-"}</td>
                      <td className="py-2.5 px-4 text-muted-foreground truncate max-w-[180px]" title={e.area_politica_publica || undefined}>
                        {rotuloArea(e.area_politica_publica)}
                      </td>
                      <td className="py-2.5 px-4 whitespace-nowrap">
                        {(() => {
                          const st = situacaoEmenda(e.situacao);
                          if (!st) return <span className="text-muted-foreground">—</span>;
                          return st.travada ? (
                            <span className="inline-flex items-center gap-1 font-semibold text-tijolo">
                              <Ban aria-hidden className="size-3.5" />
                              {st.rotulo}
                            </span>
                          ) : (
                            <span className="inline-flex items-center gap-1 font-medium text-foreground">
                              <Check aria-hidden className="size-3.5" />
                              {st.rotulo}
                            </span>
                          );
                        })()}
                      </td>
                      <td className="py-2.5 px-4 text-right tabular-nums text-foreground font-medium whitespace-nowrap">
                        {e.valor_total != null ? formatBRL(e.valor_total) : "-"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* Indicadores */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
      {Object.entries(grouped).map(([nome, indicators], gi) => {
        const latest = indicators[indicators.length - 1];
        const previous = indicators.length >= 2 ? indicators[indicators.length - 2] : null;
        const values = indicators.map((i) => i.valor);
        const color = colors[gi % colors.length];
        const isGrowing = previous ? latest.valor > previous.valor : false;

        return (
          <div
            key={nome}
            className="rounded-xl border border-muted/40 bg-card p-5 card-hover"
          >
            {/* Header row */}
            <div className="flex items-start justify-between gap-4 mb-4">
              <div className="min-w-0">
                <div className="flex items-center gap-2 mb-1">
                  <div
                    className="w-8 h-8 rounded-lg flex items-center justify-center shrink-0"
                    style={{ backgroundColor: `color-mix(in oklab, var(${color}) 10%, transparent)` }}
                  >
                    {isGrowing ? (
                      <TrendingUp className="w-4 h-4" style={{ color: `var(${color})` }} />
                    ) : (
                      <TrendingDown className="w-4 h-4" style={{ color: `var(${color})` }} />
                    )}
                  </div>
                  <h3 className="text-sm font-semibold text-foreground truncate">{nome}</h3>
                </div>
                {indicators[0].fonte && (
                  <p className="text-[11px] text-muted-foreground ml-10 truncate" title={indicators[0].fonte}>
                    Fonte: {indicators[0].fonte}
                  </p>
                )}
              </div>
              <Sparkline values={values} color={color} />
            </div>

            {/* Current value + trend */}
            <div className="flex items-baseline gap-3 ml-10 mb-4">
              <span
                className="text-2xl font-bold tabular-nums"
                style={{ color }}
                title={formatFullValue(nome, latest.valor)}
              >
                {formatValue(nome, latest.valor)}
              </span>
              <span className="text-xs text-muted-foreground tabular-nums">
                {latest.uf} {latest.ano}
              </span>
              {previous && <TrendBadge current={latest.valor} previous={previous.valor} />}
            </div>

            {/* Timeline pills */}
            <div className="flex flex-wrap gap-2 ml-10">
              {indicators.map((ind, i) => {
                const isLatest = i === indicators.length - 1;
                return (
                  <div
                    key={ind.id}
                    className={`flex flex-col items-center px-3 py-1.5 rounded-lg text-center transition-colors ${
                      isLatest
                        ? "bg-muted/60 ring-1 ring-muted"
                        : "bg-muted/20 hover:bg-muted/40"
                    }`}
                    title={formatFullValue(nome, ind.valor)}
                  >
                    <span className="text-[10px] font-medium text-muted-foreground tabular-nums">
                      {ind.ano}
                    </span>
                    <span
                      className={`text-xs font-semibold tabular-nums ${
                        isLatest ? "text-foreground" : "text-muted-foreground"
                      }`}
                    >
                      {formatValue(nome, ind.valor)}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
        );
      })}
      </div>
    </div>
  );
}
