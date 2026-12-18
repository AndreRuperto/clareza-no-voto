"use client";

import { useEffect, useState } from "react";
import { EmptyState } from "@/components/empty-state";
import { fetchFinanciamento } from "@/lib/api";
import { consultar } from "@/lib/consulta";
import { FalhaConsulta } from "@/components/falha-consulta";
import { Banknote, ExternalLink } from "lucide-react";
import { nomeCargo } from "@/lib/cargos";

interface FinanciamentoCampanha {
  id: number;
  politico_id: number;
  ano_eleicao: number;
  cargo_disputado: string;
  numero_candidato: number | null;
  total_receitas: number | null;
  total_despesas: number | null;
  doacoes_pf: number | null;
  doacoes_pj: number | null;
  fundo_partidario: number | null;
  fundo_eleitoral: number | null;
  limite_gastos: number | null;
  divida_campanha: number | null;
  bens_declarados: number | null;
  situacao_candidatura: string | null;
  fonte_url: string | null;
}

const NAO_INFORMADO = "Não informado";

/**
 * Registros antigos gravaram 0 onde o TSE não mandou o valor. Uma campanha que
 * arrecadou e "gastou zero" não existe: nesse caso os zeros são dado faltando.
 */
function dadosIncompletos(f: FinanciamentoCampanha): boolean {
  return (f.total_receitas ?? 0) > 0 && !f.total_despesas;
}

/** Valor ou "Não informado" (null, ou zero quando o registro está incompleto). */
function valorOuAusente(v: number | null, incompleto: boolean): number | null {
  if (v == null) return null;
  if (v === 0 && incompleto) return null;
  return v;
}

/** "deputado_federal" → "Deputado federal". */
function nomeCargoDisputado(cargo: string): string {
  if (cargo === "deputado_federal") return "Deputado federal";
  return nomeCargo(cargo.replace(/_/g, " "));
}

function formatBRL(value: number | null): string {
  if (value == null) return NAO_INFORMADO;
  return value.toLocaleString("pt-BR", {
    style: "currency",
    currency: "BRL",
  });
}

const SITUACAO_BADGE: Record<string, string> = {
  deferido: "bg-azul-doc-claro text-azul-doc",
  eleito: "bg-azul-doc-claro text-azul-doc",
  "2o turno": "bg-marca-texto-claro text-tinta",
  indeferido: "bg-tijolo-claro text-tijolo",
  "nao eleito": "bg-tijolo-claro text-tijolo",
  cassado: "bg-tijolo-claro text-tijolo",
  renunciou: "bg-muted/50 text-muted-foreground",
};

function getSituacaoBadge(situacao: string | null): string {
  if (!situacao) return "bg-muted/50 text-muted-foreground";
  const key = situacao.toLowerCase().replace(/[áàã]/g, "a").replace(/[éê]/g, "e").replace(/[í]/g, "i").replace(/[óô]/g, "o").replace(/[ú]/g, "u");
  return SITUACAO_BADGE[key] || "bg-muted/50 text-muted-foreground";
}

interface BarSegment {
  label: string;
  value: number;
  color: string;
  bgClass: string;
}

function RevenueBar({ data }: { data: FinanciamentoCampanha }) {
  const segments: BarSegment[] = [
    { label: "Doações PF", value: data.doacoes_pf ?? 0, color: "var(--azul-doc)", bgClass: "bg-azul-doc" },
    { label: "Doações PJ", value: data.doacoes_pj ?? 0, color: "var(--tinta)", bgClass: "bg-tinta" },
    { label: "Fundo Partidário", value: data.fundo_partidario ?? 0, color: "var(--tijolo)", bgClass: "bg-tijolo" },
    { label: "Fundo Eleitoral", value: data.fundo_eleitoral ?? 0, color: "var(--ameixa)", bgClass: "bg-ameixa" },
  ].filter((s) => s.value > 0);

  const total = segments.reduce((sum, s) => sum + s.value, 0);
  if (total === 0) return null;

  return (
    <div className="mt-4 space-y-2">
      {/* Bar */}
      <div className="flex h-3 rounded-full overflow-hidden bg-muted/30">
        {segments.map((s) => (
          <div
            key={s.label}
            className="h-full transition-all duration-500"
            style={{
              width: `${(s.value / total) * 100}%`,
              backgroundColor: s.color,
            }}
            title={`${s.label}: ${formatBRL(s.value)}`}
          />
        ))}
      </div>

      {/* Legend */}
      <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground">
        {segments.map((s) => (
          <span key={s.label} className="inline-flex items-center gap-1.5">
            <span
              className="inline-block w-2.5 h-2.5 rounded-full"
              style={{ backgroundColor: s.color }}
            />
            {s.label}: {formatBRL(s.value)}
          </span>
        ))}
      </div>
    </div>
  );
}

export function TabFinanciamento({ politicoId }: { politicoId: number }) {
  const [data, setData] = useState<FinanciamentoCampanha[]>([]);
  // Falha não é ausência: guarda se a consulta respondeu
  const [ok, setOk] = useState(true);
  const [tentativa, setTentativa] = useState(0);
  // Carregando enquanto a última resposta não for a deste político (e desta tentativa)
  const chave = `${politicoId}:${tentativa}`;
  const [carregado, setCarregado] = useState<string | null>(null);
  const loading = carregado !== chave;

  useEffect(() => {
    let ativo = true;
    const atual = `${politicoId}:${tentativa}`;
    consultar<FinanciamentoCampanha[]>(fetchFinanciamento(politicoId)).then((r) => {
      if (!ativo) return;
      setOk(r.ok);
      setData(r.ok ? r.dados : []);
      setCarregado(atual);
    });
    return () => { ativo = false; };
  }, [politicoId, tentativa]);

  if (loading)
    return (
      <div className="py-12 text-center text-muted-foreground animate-pulse-soft">
        Carregando financiamento de campanha...
      </div>
    );

  if (!ok)
    return (
      <FalhaConsulta
        texto="Os dados de financiamento de campanha não responderam. Isso não quer dizer que não haja registros."
        onTentar={() => setTentativa((t) => t + 1)}
      />
    );

  if (data.length === 0)
    return (
      <EmptyState
        icon={Banknote}
        title="Nenhum dado de financiamento"
        description="Ainda não há dados de financiamento de campanha registrados para este político."
      />
    );

  const sorted = [...data].sort((a, b) => b.ano_eleicao - a.ano_eleicao);

  return (
    <div className="space-y-4">
      {sorted.map((f) => {
        const incompleto = dadosIncompletos(f);
        const despesas = valorOuAusente(f.total_despesas, incompleto);
        const divida = valorOuAusente(f.divida_campanha, incompleto);
        return (
        <div
          key={f.id}
          className="border border-filete  rounded-xl p-5 bg-card card-hover"
        >
          {/* Header */}
          <div className="flex items-center gap-2 flex-wrap mb-4">
            <h3 className="font-bold text-lg text-foreground tabular-nums">
              {f.ano_eleicao}
            </h3>
            <span className="text-sm text-muted-foreground">
              {nomeCargoDisputado(f.cargo_disputado)}
            </span>
            {f.situacao_candidatura && (
              <span
                className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold ${getSituacaoBadge(f.situacao_candidatura)}`}
              >
                {f.situacao_candidatura}
              </span>
            )}
          </div>

          {/* Main KPIs */}
          <div className="grid grid-cols-2 gap-4 mb-4">
            <div className="text-center p-3 rounded-lg bg-muted/20">
              <p className="text-xs text-muted-foreground mb-1">
                Arrecadou
              </p>
              <p className="num text-xl font-semibold text-tinta">
                {formatBRL(f.total_receitas)}
              </p>
            </div>
            <div className="text-center p-3 rounded-lg bg-muted/20">
              <p className="text-xs text-muted-foreground mb-1">
                Gastou
              </p>
              {despesas == null ? (
                <p className="py-1 text-sm text-muted-foreground">Não informado pelo TSE</p>
              ) : (
                <p className="num text-xl font-semibold text-tinta">{formatBRL(despesas)}</p>
              )}
            </div>
          </div>

          {/* Revenue breakdown bar */}
          <RevenueBar data={f} />

          {/* Secondary stats */}
          {(f.bens_declarados != null || f.limite_gastos != null || divida != null) && (
            <div className="grid grid-cols-3 gap-3 mt-4 pt-4 border-t border-muted/30">
              {f.bens_declarados != null && (
                <div>
                  <p className="text-xs text-muted-foreground">Bens declarados</p>
                  <p className="text-sm font-semibold text-foreground tabular-nums">
                    {formatBRL(f.bens_declarados)}
                  </p>
                </div>
              )}
              {f.limite_gastos != null && (
                <div>
                  <p className="text-xs text-muted-foreground">Limite de gastos</p>
                  <p className="text-sm font-semibold text-foreground tabular-nums">
                    {formatBRL(f.limite_gastos)}
                  </p>
                </div>
              )}
              {divida != null && (
                <div>
                  <p className="text-xs text-muted-foreground">Dívida de campanha</p>
                  <p className="text-sm font-semibold text-foreground tabular-nums">
                    {formatBRL(divida)}
                  </p>
                </div>
              )}
            </div>
          )}

          {/* Source link */}
          {f.fonte_url && (
            <div className="mt-3 pt-2 border-t border-muted/30">
              <a
                href={f.fonte_url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 text-xs text-tinta hover:underline transition-colors"
              >
                <ExternalLink className="w-3 h-3" />
                Ver fonte
              </a>
            </div>
          )}
        </div>
        );
      })}
    </div>
  );
}
