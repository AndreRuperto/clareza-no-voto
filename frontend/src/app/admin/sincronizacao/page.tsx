"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  AlertTriangle, ArrowLeft, CheckCircle2, CircleSlash, Clock, Loader2, Play, RefreshCw, XCircle,
} from "lucide-react";
import { Navbar } from "@/components/navbar";
import { useAuth } from "@/lib/auth";
import { fetchPainelSincronizacao, rodarJobSincronizacao } from "@/lib/api";

interface Execucao {
  id: number;
  job: string;
  origem: string;
  executor: string | null;
  status: string;
  progresso: string | null;
  registros: number | null;
  inicio: string | null;
  fim: string | null;
  batimento: string | null;
  erro: string | null;
}
interface Job {
  chave: string;
  titulo: string;
  descricao: string;
  aceita_periodo: boolean;
  periodo_padrao: number | null;
  em_andamento: Execucao | null;
  ultima: Execucao | null;
}
interface Painel {
  jobs: Job[];
  rotina_devida: boolean;
  historico: Execucao[];
}

const PERIODOS = [
  { dias: 30, rotulo: "Últimos 30 dias" },
  { dias: 60, rotulo: "Últimos 60 dias" },
  { dias: 90, rotulo: "Últimos 90 dias" },
  { dias: 365, rotulo: "Último ano" },
  { dias: 1400, rotulo: "Desde fev/2023 (mandato todo)" },
];

const STATUS: Record<string, { rotulo: string; cor: string; Icone: typeof CheckCircle2 }> = {
  na_fila: { rotulo: "Na fila", cor: "text-muted-foreground", Icone: Clock },
  executando: { rotulo: "Rodando", cor: "text-civic-blue-light dark:text-civic-blue", Icone: Loader2 },
  sucesso: { rotulo: "Concluído", cor: "text-civic-green", Icone: CheckCircle2 },
  parcial: { rotulo: "Concluído com erros", cor: "text-civic-amber", Icone: AlertTriangle },
  erro: { rotulo: "Falhou", cor: "text-civic-red", Icone: XCircle },
  interrompido: { rotulo: "Interrompido", cor: "text-civic-amber", Icone: CircleSlash },
};
const ORIGEM: Record<string, string> = {
  painel: "Botão do painel", agendado: "Agendamento diário", cron: "Cron do Railway", manual: "Manual",
};
const EXECUTOR: Record<string, string> = { celery: "Worker", api: "API", cron: "Cron" };

function StatusTag({ status }: { status: string }) {
  const s = STATUS[status] ?? { rotulo: status, cor: "text-muted-foreground", Icone: Clock };
  const girando = status === "executando";
  return (
    <span className={`inline-flex items-center gap-1.5 text-sm font-medium ${s.cor}`}>
      <s.Icone size={15} aria-hidden className={girando ? "motion-safe:animate-spin" : undefined} />
      {s.rotulo}
    </span>
  );
}

function quando(iso: string | null) {
  if (!iso) return "—";
  const d = new Date(iso);
  const min = Math.round((Date.now() - d.getTime()) / 60000);
  if (min < 1) return "agora há pouco";
  if (min < 60) return `há ${min} min`;
  const h = Math.round(min / 60);
  if (h < 24) return `há ${h} h`;
  return d.toLocaleString("pt-BR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
}

function duracao(ini: string | null, fim: string | null) {
  if (!ini) return "";
  const s = Math.max(0, ((fim ? new Date(fim) : new Date()).getTime() - new Date(ini).getTime()) / 1000);
  if (s < 60) return `${Math.round(s)} s`;
  if (s < 3600) return `${Math.round(s / 60)} min`;
  return `${Math.floor(s / 3600)} h ${Math.round((s % 3600) / 60)} min`;
}

export default function PainelSincronizacao() {
  const { token, isAuthenticated, pronto } = useAuth();
  const router = useRouter();
  const [painel, setPainel] = useState<Painel | null>(null);
  const [erro, setErro] = useState("");
  const [aviso, setAviso] = useState("");
  const [disparando, setDisparando] = useState<string | null>(null);
  const [periodos, setPeriodos] = useState<Record<string, number>>({});
  const [carregando, setCarregando] = useState(true);
  const temporizador = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    if (pronto && !isAuthenticated) router.push("/login");
  }, [pronto, isAuthenticated, router]);

  const carregar = useCallback(async () => {
    if (!token) return;
    try {
      const dados: Painel = await fetchPainelSincronizacao(token);
      setPainel(dados);
      setErro("");
    } catch (e) {
      setErro(e instanceof Error ? e.message : "Não foi possível carregar o painel.");
    } finally {
      setCarregando(false);
    }
  }, [token]);

  // Atualiza a cada 5 s enquanto algo roda; a cada 30 s quando está tudo parado
  const algoRodando = !!painel?.jobs.some(j => j.em_andamento);
  useEffect(() => {
    if (!token || !isAuthenticated) return;
    let vivo = true;
    const ciclo = async () => {
      await carregar();
      if (vivo) temporizador.current = setTimeout(ciclo, algoRodando ? 5000 : 30000);
    };
    ciclo();
    return () => {
      vivo = false;
      if (temporizador.current) clearTimeout(temporizador.current);
    };
  }, [token, isAuthenticated, carregar, algoRodando]);

  async function rodar(job: Job) {
    if (!token) return;
    setDisparando(job.chave);
    setAviso("");
    try {
      const dias = job.aceita_periodo ? periodos[job.chave] ?? job.periodo_padrao ?? undefined : undefined;
      const r = await rodarJobSincronizacao(token, job.chave, dias);
      setAviso(r.executor === "celery"
        ? `${job.titulo}: enviado para o worker.`
        : `${job.titulo}: rodando na própria API. ${r.aviso ?? ""}`.trim());
      await carregar();
    } catch (e) {
      setAviso(e instanceof Error ? e.message : "Não foi possível iniciar.");
    } finally {
      setDisparando(null);
    }
  }

  if (!isAuthenticated || !token) return null;

  const rotina = painel?.jobs.find(j => j.chave === "rotina_diaria");
  const tudo = painel?.jobs.find(j => j.chave === "tudo");
  const demais = painel?.jobs.filter(j => j.chave !== "rotina_diaria" && j.chave !== "tudo") ?? [];
  const ultimaRotina = rotina?.ultima;
  const proxima = ultimaRotina?.inicio
    ? new Date(new Date(ultimaRotina.inicio).getTime() + 24 * 3600 * 1000)
    : null;

  return (
    <>
      <Navbar />
      <main className="mx-auto max-w-5xl px-4 py-8 space-y-8">
        <header className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <Link href="/admin" className="inline-flex min-h-11 items-center gap-1 text-sm text-muted-foreground hover:text-foreground">
              <ArrowLeft size={15} aria-hidden /> Administração
            </Link>
            <h1 className="text-2xl font-bold text-foreground">Sincronização dos dados</h1>
            <p className="mt-1 max-w-prose text-sm text-muted-foreground">
              Busca dados novos nas APIs da Câmara, do Senado e de outras fontes oficiais. A atualização
              diária roda sozinha; aqui você também roda qualquer parte quando quiser.
            </p>
          </div>
          <button
            type="button"
            onClick={() => { setCarregando(true); carregar(); }}
            className="inline-flex min-h-11 items-center gap-2 rounded-lg border border-border bg-card px-4 text-sm text-foreground hover:bg-muted"
          >
            <RefreshCw size={15} aria-hidden className={carregando ? "motion-safe:animate-spin" : undefined} />
            Atualizar painel
          </button>
        </header>

        {erro && (
          <p role="alert" className="rounded-lg border border-civic-red p-4 text-sm text-civic-red">
            {erro}. Só administradores acessam esta página; se você é admin, confira se a API está no ar.
          </p>
        )}
        <p aria-live="polite" className={aviso ? "rounded-lg bg-muted px-4 py-3 text-sm text-foreground" : "sr-only"}>
          {aviso}
        </p>

        {rotina && (
          <section aria-labelledby="titulo-rotina" className="rounded-2xl border-2 border-civic-blue/40 bg-card p-5 sm:p-6">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div className="min-w-0 flex-1 basis-72">
                <h2 id="titulo-rotina" className="text-lg font-semibold text-foreground">{rotina.titulo}</h2>
                <p className="mt-1 max-w-prose text-sm text-muted-foreground">{rotina.descricao}</p>
              </div>
              <BotaoRodar job={rotina} disparando={disparando} onRodar={rodar} />
            </div>
            <dl className="mt-5 grid gap-4 text-sm sm:grid-cols-3">
              <div>
                <dt className="text-muted-foreground">Última</dt>
                <dd className="mt-1">
                  {ultimaRotina ? (
                    <span className="flex flex-col gap-0.5">
                      <StatusTag status={ultimaRotina.status} />
                      <span className="text-muted-foreground">{quando(ultimaRotina.inicio)} · {ORIGEM[ultimaRotina.origem] ?? ultimaRotina.origem}</span>
                    </span>
                  ) : "Ainda não rodou"}
                </dd>
              </div>
              <div>
                <dt className="text-muted-foreground">Próxima automática</dt>
                <dd className="mt-1 text-foreground">
                  {rotina.em_andamento ? "Rodando agora"
                    : painel?.rotina_devida || !proxima ? "Nos próximos 15 minutos"
                    : proxima.toLocaleString("pt-BR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" })}
                </dd>
              </div>
              <div>
                <dt className="text-muted-foreground">Registros novos na última</dt>
                <dd className="mt-1 tabular-nums text-foreground">
                  {ultimaRotina?.registros != null ? ultimaRotina.registros.toLocaleString("pt-BR") : "—"}
                </dd>
              </div>
            </dl>
            {rotina.em_andamento && <Andamento e={rotina.em_andamento} />}
          </section>
        )}

        {tudo && (
          <section aria-labelledby="titulo-tudo" className="rounded-xl border border-border bg-card p-4 sm:p-5">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div className="min-w-0 flex-1 basis-64">
                <h2 id="titulo-tudo" className="font-semibold text-foreground">{tudo.titulo}</h2>
                <p className="mt-0.5 max-w-prose text-sm text-muted-foreground">{tudo.descricao}</p>
                <p className="mt-2 text-xs text-muted-foreground">
                  {tudo.ultima ? <>Última: <StatusInline e={tudo.ultima} /></> : "Ainda não rodou por este painel"}
                </p>
              </div>
              <BotaoRodar job={tudo} disparando={disparando} onRodar={rodar} />
            </div>
            {tudo.em_andamento && <Andamento e={tudo.em_andamento} />}
          </section>
        )}

        <section aria-labelledby="titulo-partes">
          <h2 id="titulo-partes" className="mb-3 text-lg font-semibold text-foreground">Rodar uma parte</h2>
          <ul className="divide-y divide-border rounded-xl border border-border bg-card">
            {demais.map(job => (
              <li key={job.chave} className="p-4 sm:p-5">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0 flex-1 basis-64">
                    <h3 className="font-medium text-foreground">{job.titulo}</h3>
                    <p className="mt-0.5 text-sm text-muted-foreground">{job.descricao}</p>
                    <p className="mt-2 text-xs text-muted-foreground">
                      {job.ultima
                        ? <>Última: <StatusInline e={job.ultima} /></>
                        : "Ainda não rodou por este painel"}
                    </p>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    {job.aceita_periodo && (
                      <>
                        <label htmlFor={`periodo-${job.chave}`} className="sr-only">Período de {job.titulo}</label>
                        <select
                          id={`periodo-${job.chave}`}
                          value={periodos[job.chave] ?? job.periodo_padrao ?? 30}
                          onChange={e => setPeriodos(p => ({ ...p, [job.chave]: Number(e.target.value) }))}
                          disabled={!!job.em_andamento}
                          className="min-h-11 rounded-lg border border-border bg-background px-3 text-sm text-foreground"
                        >
                          {PERIODOS.map(p => <option key={p.dias} value={p.dias}>{p.rotulo}</option>)}
                        </select>
                      </>
                    )}
                    <BotaoRodar job={job} disparando={disparando} onRodar={rodar} />
                  </div>
                </div>
                {job.em_andamento && <Andamento e={job.em_andamento} />}
              </li>
            ))}
          </ul>
        </section>

        <section aria-labelledby="titulo-historico">
          <h2 id="titulo-historico" className="mb-3 text-lg font-semibold text-foreground">Histórico</h2>
          {!painel?.historico.length ? (
            <p className="text-sm text-muted-foreground">
              Nenhuma execução registrada ainda. A primeira atualização diária começa poucos minutos depois
              que a API sobe.
            </p>
          ) : (
            <div className="overflow-x-auto rounded-xl border border-border bg-card">
              <table className="w-full min-w-[640px] text-sm">
                <thead>
                  <tr className="border-b border-border text-left text-muted-foreground">
                    <th scope="col" className="px-4 py-3 font-medium">O quê</th>
                    <th scope="col" className="px-4 py-3 font-medium">Resultado</th>
                    <th scope="col" className="px-4 py-3 font-medium">Início</th>
                    <th scope="col" className="px-4 py-3 font-medium">Duração</th>
                    <th scope="col" className="px-4 py-3 font-medium">Quem disparou / onde rodou</th>
                    <th scope="col" className="px-4 py-3 text-right font-medium">Registros</th>
                  </tr>
                </thead>
                <tbody>
                  {painel.historico.map(e => (
                    <tr key={e.id} className="border-b border-border/50 align-top last:border-0">
                      <td className="px-4 py-3 text-foreground">
                        {painel.jobs.find(j => j.chave === e.job)?.titulo ?? e.job}
                        {e.erro && (
                          <details className="mt-1">
                            <summary className="cursor-pointer text-xs text-civic-red">Ver erros</summary>
                            <pre className="mt-1 max-w-md whitespace-pre-wrap break-words text-xs text-muted-foreground">{e.erro}</pre>
                          </details>
                        )}
                      </td>
                      <td className="px-4 py-3"><StatusTag status={e.status} /></td>
                      <td className="whitespace-nowrap px-4 py-3 text-muted-foreground">{quando(e.inicio)}</td>
                      <td className="whitespace-nowrap px-4 py-3 text-muted-foreground">{duracao(e.inicio, e.fim)}</td>
                      <td className="px-4 py-3 text-muted-foreground">
                        {ORIGEM[e.origem] ?? e.origem}{e.executor ? ` · ${EXECUTOR[e.executor] ?? e.executor}` : ""}
                      </td>
                      <td className="px-4 py-3 text-right tabular-nums text-foreground">
                        {e.registros != null ? e.registros.toLocaleString("pt-BR") : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </main>
    </>
  );
}

function BotaoRodar({ job, disparando, onRodar }: {
  job: Job; disparando: string | null; onRodar: (j: Job) => void;
}) {
  const rodando = !!job.em_andamento;
  const iniciando = disparando === job.chave;
  return (
    <button
      type="button"
      onClick={() => onRodar(job)}
      disabled={rodando || iniciando}
      className="inline-flex min-h-11 items-center gap-2 rounded-lg bg-civic-blue px-4 text-sm font-medium text-white dark:text-background hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-60"
    >
      {rodando || iniciando
        ? <Loader2 size={15} aria-hidden className="motion-safe:animate-spin" />
        : <Play size={15} aria-hidden />}
      {rodando ? "Rodando" : iniciando ? "Iniciando" : "Rodar agora"}
    </button>
  );
}

function StatusInline({ e }: { e: Execucao }) {
  const s = STATUS[e.status];
  return (
    <span>
      <span className={s?.cor}>{s?.rotulo ?? e.status}</span> {quando(e.inicio)}
      {e.registros != null && ` · ${e.registros.toLocaleString("pt-BR")} registros`}
    </span>
  );
}

function Andamento({ e }: { e: Execucao }) {
  return (
    <div className="mt-4 rounded-lg bg-muted px-4 py-3 text-sm" aria-live="polite">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <StatusTag status={e.status} />
        <span className="text-xs text-muted-foreground">
          {EXECUTOR[e.executor ?? ""] ? `No ${EXECUTOR[e.executor!].toLowerCase()} · ` : ""}há {duracao(e.inicio, null)}
        </span>
      </div>
      {e.progresso && <p className="mt-1 text-foreground">{e.progresso}</p>}
    </div>
  );
}
