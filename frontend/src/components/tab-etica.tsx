"use client";

import { useEffect, useState } from "react";
import { EmptyState } from "@/components/empty-state";
import { fetchEtica, fetchProcessos } from "@/lib/api";
import { consultar } from "@/lib/consulta";
import { FalhaConsulta, AvisoFontePendente } from "@/components/falha-consulta";
import { formatDate } from "@/lib/votacao-utils";
import { EXPLICACAO_VINCULO, rotuloPapel } from "@/lib/processos";
import { Estado } from "@/components/ui/estado";
import {
  Scale,
  Gavel,
  AlertTriangle,
  FileText,
  ExternalLink,
} from "lucide-react";

interface Etica {
  id: number;
  tipo: string;
  descricao: string;
  data: string | null;
  status: string;
  fonte_url?: string | null;
  /** Falso em registro de carga em massa que ninguém conferiu na fonte (ADR 008). */
  conferido?: boolean;
}

interface Processo {
  id: number;
  politico_id: number;
  numero_processo: string;
  numero_formatado: string | null;
  tribunal: string | null;
  classe: string | null;
  assunto: string | null;
  orgao_julgador: string | null;
  data_ajuizamento: string | null;
  data_ultima_atualizacao: string | null;
  grau: string | null;
  polo: string | null;
  papel?: string | null;
  descricao_movimentacao: string | null;
}

const STATUS_CONFIG: Record<string, { label: string; border: string; badge: string; iconBg: string }> = {
  em_andamento: {
    label: "Em andamento",
    border: "",
    badge: "bg-marca-texto-claro text-tinta",
    iconBg: "bg-marca-texto-claro text-tinta",
  },
  concluido: {
    label: "Concluído",
    border: "",
    badge: "bg-marca-texto-claro text-tinta",
    iconBg: "bg-marca-texto-claro text-tinta",
  },
  arquivado: {
    label: "Arquivado",
    border: "",
    badge: "bg-muted/50 text-muted-foreground",
    iconBg: "bg-muted/50 text-muted-foreground",
  },
  // A fonte prova o caso, mas a decisão final não foi achada: "Em andamento" afirmaria o que não se sabe
  sem_desfecho: {
    label: "Desfecho não localizado",
    border: "",
    badge: "bg-muted/50 text-muted-foreground",
    iconBg: "bg-muted/50 text-muted-foreground",
  },
  // O Conselho terminou a parte dele; arquivamento ou punição, o resultado está na ficha da Câmara
  encerrado_conselho: {
    label: "Encerrado no Conselho",
    border: "",
    badge: "bg-muted/50 text-muted-foreground",
    iconBg: "bg-muted/50 text-muted-foreground",
  },
  prejudicado: {
    label: "Prejudicado",
    border: "",
    badge: "bg-muted/50 text-muted-foreground",
    iconBg: "bg-muted/50 text-muted-foreground",
  },
  retirado: {
    label: "Retirado pelo autor",
    border: "",
    badge: "bg-muted/50 text-muted-foreground",
    iconBg: "bg-muted/50 text-muted-foreground",
  },
  condenado: {
    label: "Condenado",
    border: "",
    badge: "bg-ameixa-claro text-ameixa",
    iconBg: "bg-ameixa-claro text-ameixa",
  },
  absolvido: {
    label: "Absolvido",
    border: "",
    badge: "bg-muted/50 text-muted-foreground",
    iconBg: "bg-muted/50 text-muted-foreground",
  },
};

const TIPO_ICON: Record<string, typeof Scale> = {
  "quebra de decoro": Scale,
  "condenação criminal": Gavel,
  "conduta incompatível": AlertTriangle,
  "representação": FileText,
  "processo disciplinar": FileText,
};

function getTipoIcon(tipo: string) {
  const key = tipo.toLowerCase();
  return TIPO_ICON[key] || FileText;
}

/** Data que só tem o ano (gravada como 1º de janeiro) aparece só com o ano. */
function dataOuAno(d: string): string {
  return /-01-01$/.test(d) ? d.slice(0, 4) : formatDate(d);
}

/** Tribunais que o coletor consulta no DataJud (backend/app/workers/sync_processos.py). */
const TRIBUNAIS_CONSULTADOS = "STJ, TSE, TRF1 e TRF3";

function plural(n: number, um: string, varios: string) {
  return `${n} ${n === 1 ? um : varios}`;
}

function capitalize(s: string) {
  return s.charAt(0).toUpperCase() + s.slice(1);
}

export function TabEtica({ politicoId }: { politicoId: number }) {
  const [data, setData] = useState<Etica[]>([]);
  const [processos, setProcessos] = useState<Processo[]>([]);
  // Falha não é ausência: cada fonte guarda se respondeu
  const [eticaOk, setEticaOk] = useState(true);
  const [processosOk, setProcessosOk] = useState(true);
  const [tentativa, setTentativa] = useState(0);
  // Carregando enquanto a última resposta não for a deste político (e desta tentativa)
  const chave = `${politicoId}:${tentativa}`;
  const [carregado, setCarregado] = useState<string | null>(null);
  const loading = carregado !== chave;
  const tentarDeNovo = () => setTentativa((t) => t + 1);

  useEffect(() => {
    let ativo = true;
    const atual = `${politicoId}:${tentativa}`;
    Promise.all([consultar<Etica[]>(fetchEtica(politicoId)), consultar<Processo[]>(fetchProcessos(politicoId))]).then(
      ([e, p]) => {
        if (!ativo) return;
        setEticaOk(e.ok);
        setData(e.ok ? e.dados : []);
        setProcessosOk(p.ok);
        setProcessos(p.ok ? p.dados : []);
        setCarregado(atual);
      },
    );
    return () => { ativo = false; };
  }, [politicoId, tentativa]);

  if (loading)
    return (
      <div className="py-12 text-center text-muted-foreground animate-pulse-soft">
        Carregando apontamentos...
      </div>
    );

  if (!eticaOk && !processosOk)
    return (
      <FalhaConsulta
        texto="Os registros de ética e o DataJud não responderam. Isso não quer dizer que não haja processos."
        onTentar={tentarDeNovo}
      />
    );

  if (eticaOk && processosOk && data.length === 0 && processos.length === 0)
    return (
      <EmptyState
        icon={Scale}
        title="Nenhum registro encontrado nesta consulta"
        description={`Sem registros de ética e sem processo com identidade confirmada nos tribunais consultados (${TRIBUNAIS_CONSULTADOS}). ${EXPLICACAO_VINCULO}`}
      />
    );

  return (
    <div>
      {(!eticaOk || !processosOk) && (
        <div className="mb-5">
          <AvisoFontePendente
            texto={
              !eticaOk
                ? "Não foi possível consultar os registros de ética agora. O que aparece abaixo veio só do DataJud."
                : "Não foi possível consultar o DataJud agora. Os processos judiciais podem não aparecer aqui."
            }
            onTentar={tentarDeNovo}
          />
        </div>
      )}
      {(() => {
        // Conta pela situação, não pela origem: uma condenação registrada à mão
        // não pode aparecer ao lado de "0 processos judiciais".
        const conta = (st: string) => data.filter((a) => a.status === st).length;
        const partes = [
          conta("em_andamento") > 0 && plural(conta("em_andamento"), "em andamento", "em andamento"),
          conta("sem_desfecho") > 0 && `${conta("sem_desfecho")} sem desfecho localizado`,
          conta("condenado") > 0 && plural(conta("condenado"), "condenação", "condenações"),
          conta("concluido") > 0 && plural(conta("concluido"), "concluído", "concluídos"),
          conta("encerrado_conselho") > 0 &&
            plural(conta("encerrado_conselho"), "encerrado no Conselho", "encerrados no Conselho"),
          conta("prejudicado") > 0 && plural(conta("prejudicado"), "prejudicado", "prejudicados"),
          conta("retirado") > 0 && plural(conta("retirado"), "retirado pelo autor", "retirados pelos autores"),
          conta("arquivado") > 0 && plural(conta("arquivado"), "arquivado", "arquivados"),
          conta("absolvido") > 0 && plural(conta("absolvido"), "absolvição", "absolvições"),
        ].filter(Boolean) as string[];
        return (
          <div className="mb-5 space-y-1 text-sm text-muted-foreground">
            {eticaOk && (
              <p>
                <span className="text-lg font-bold text-foreground tabular-nums">{data.length}</span>{" "}
                {data.length === 1 ? "registro" : "registros"} de ética e Justiça
                {partes.length > 0 && <>: {partes.join(", ")}</>}
              </p>
            )}
            {processosOk && (
              <p>
                {processos.length > 0
                  ? `${plural(processos.length, "processo com identidade confirmada", "processos com identidade confirmada")} no DataJud, listados abaixo.`
                  : `Nenhum processo com identidade confirmada nos tribunais consultados (${TRIBUNAIS_CONSULTADOS}). ${EXPLICACAO_VINCULO}`}
              </p>
            )}
          </div>
        );
      })()}

      {/* Ethics Timeline layout */}
      {data.length > 0 && (
        <div className="relative">
          {/* Vertical line */}
          <div className="absolute left-5 top-0 bottom-0 w-px bg-muted/40" />

          <div className="space-y-4">
            {data.map((a) => {
              const statusCfg = STATUS_CONFIG[a.status];
              const Icon = getTipoIcon(a.tipo);

              return (
                <div
                  key={a.id}
                  className="relative pl-12"
                >
                  {/* Timeline dot with icon */}
                  <div
                    className={`absolute left-2.5 top-4 w-5 h-5 rounded-full flex items-center justify-center ${statusCfg?.iconBg || "bg-muted/50 text-muted-foreground"}`}
                  >
                    <Icon className="w-3 h-3" />
                  </div>

                  {/* Card */}
                  <div
                    className={`border border-filete rounded-xl p-4 bg-card card-hover ${statusCfg?.border || ""}`}
                  >
                    {/* Header: type + status badge */}
                    <div className="flex flex-wrap items-start justify-between gap-x-3 gap-y-1.5">
                      <span className="text-sm font-semibold text-foreground">
                        {capitalize(a.tipo)}
                      </span>
                      {statusCfg && (
                        <span
                          className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold shrink-0 ${statusCfg.badge}`}
                        >
                          {statusCfg.label}
                        </span>
                      )}
                      {!statusCfg && a.status && (
                        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-muted/50 text-muted-foreground shrink-0">
                          {a.status.replace(/_/g, " ")}
                        </span>
                      )}
                    </div>

                    {/* Description */}
                    {a.descricao && (
                      <p className="mt-2 text-sm text-muted-foreground leading-relaxed">
                        {a.descricao}
                      </p>
                    )}

                    {a.status === "sem_desfecho" && (
                      <p className="mt-3 text-xs text-muted-foreground">
                        Não encontramos a decisão final. O caso pode já ter terminado, inclusive a favor da pessoa.
                      </p>
                    )}

                    {a.conferido === false && (
                      <p className="mt-3 flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-muted-foreground">
                        <Estado tipo="nao-conferido" pequeno />
                        Registro reunido em lote e ainda não conferido na fonte. Abra a fonte antes de tirar conclusões.
                      </p>
                    )}

                    {/* Footer: date + source */}
                    <div className="flex items-center gap-3 mt-3 pt-2 border-t border-muted/30 text-xs text-muted-foreground">
                      {a.data && (
                        <span className="tabular-nums">{dataOuAno(a.data)}</span>
                      )}
                      {a.fonte_url && (
                        <a
                          href={a.fonte_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-primary text-primary-foreground hover:opacity-80 transition-colors"
                        >
                          <ExternalLink className="w-3 h-3" />
                          Ver fonte
                        </a>
                      )}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Processos Judiciais section */}
      {processos.length > 0 && (
        <div className="mt-8">
          <h3 className="text-base font-semibold text-foreground mb-4 flex items-center gap-2">
            <Gavel className="w-4 h-4" />
            Processos Judiciais
            <span className="text-sm font-normal text-muted-foreground">
              ({processos.length})
            </span>
          </h3>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {processos.map((p) => {
              const papel = rotuloPapel(p);
              return (
                <div
                  key={p.id}
                  className="rounded-xl border bg-card p-4 card-hover"
                >
                  {/* Top row: tribunal + polo */}
                  <div className="flex items-center gap-2 mb-2">
                    <span className="px-2 py-0.5 rounded text-[11px] font-bold bg-foreground/10 text-foreground">
                      {p.tribunal}
                    </span>
                    {papel && (
                      <span className="px-2 py-0.5 rounded-full text-[11px] font-semibold bg-grafite-claro text-tinta">
                        {papel}
                      </span>
                    )}
                    {p.grau && (
                      <span className="text-[11px] text-muted-foreground">{p.grau}</span>
                    )}
                  </div>

                  {/* Classe (main title) */}
                  <p className="font-semibold text-sm text-foreground leading-snug">
                    {p.classe || "Processo"}
                  </p>

                  {/* Assunto */}
                  {p.assunto && (
                    <p className="text-xs text-muted-foreground mt-0.5">{p.assunto}</p>
                  )}

                  {/* Last movement */}
                  {p.descricao_movimentacao && (
                    <p className="text-xs text-muted-foreground mt-2 px-2 py-1.5 rounded bg-muted/20 leading-relaxed">
                      {p.descricao_movimentacao}
                    </p>
                  )}

                  {/* Footer */}
                  <div className="flex flex-wrap items-center gap-x-3 gap-y-1 mt-3 pt-2 border-t border-muted/20 text-[11px] text-muted-foreground">
                    <span className="font-mono tabular-nums">
                      {p.numero_formatado || p.numero_processo}
                    </span>
                    {p.data_ultima_atualizacao && (
                      <span className="tabular-nums">
                        Atualizado: {formatDate(p.data_ultima_atualizacao)}
                      </span>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
