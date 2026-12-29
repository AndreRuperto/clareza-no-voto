"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowLeft, Loader2, Play, RefreshCw,
} from "lucide-react";
import { Navbar } from "@/components/navbar";
import { useAuth } from "@/lib/auth";
import { fetchPainelSincronizacao, rodarJobSincronizacao } from "@/lib/api";
import { Estado, type TipoEstado } from "@/components/ui/estado";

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

// Verde e vermelho só existem aqui: são o estado do sistema, não de pessoas (prancha "Estados do domínio")
const STATUS: Record<string, { rotulo: string; tipo: TipoEstado; cor: string }> = {
  na_fila: { rotulo: "Na fila", tipo: "atualizando", cor: "text-grafite" },
  executando: { rotulo: "Rodando", tipo: "rodando", cor: "text-azul-doc" },
  sucesso: { rotulo: "Concluído", tipo: "concluido", cor: "text-ok" },
  parcial: { rotulo: "Concluído com erros", tipo: "com-erros", cor: "text-tinta" },
  erro: { rotulo: "Falhou", tipo: "falhou", cor: "text-falha" },
  interrompido: { rotulo: "Interrompido", tipo: "com-erros", cor: "text-tinta" },
};
const ORIGEM: Record<string, string> = {
  painel: "Botão do painel", agendado: "Agendamento diário", cron: "Cron do Railway", manual: "Manual",
  pc: "Tarefa no PC",
};
const EXECUTOR: Record<string, string> = { celery: "Worker", api: "API", cron: "Cron", pc: "PC" };

function StatusTag({ status }: { status: string }) {
  const s = STATUS[status] ?? { rotulo: status, tipo: "atualizando" as const };
  return <Estado tipo={s.tipo}>{s.rotulo}</Estado>;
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
      <main className="mx-auto max-w-5xl space-y-8 px-4 pb-16 pt-6">
        <header className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <Link href="/admin" className="inline-flex min-h-11 items-center gap-1 text-sm font-semibold text-azul-doc">
              <ArrowLeft size={15} aria-hidden /> Administração
            </Link>
            <h1 className="text-[32px] font-extrabold leading-tight tracking-tight text-tinta">Sincronização dos dados</h1>
            <p className="mt-1 max-w-prose text-sm text-tinta-2">
              Busca dados novos nas APIs da Câmara, do Senado e de outras fontes oficiais. A atualização
              diária roda sozinha; aqui você também roda qualquer parte quando quiser.
            </p>
          </div>
          <button
            type="button"
            onClick={() => { setCarregando(true); carregar(); }}
            className="inline-flex min-h-11 items-center gap-2 rounded-lg border-[1.5px] border-tinta bg-folha px-4 text-sm font-semibold text-tinta hover:bg-grafite-claro"
          >
            <RefreshCw size={15} aria-hidden className={carregando ? "motion-safe:animate-spin" : undefined} />
            Atualizar painel
          </button>
        </header>

        {erro && (
          <p role="alert" className="rounded-xl border border-falha bg-falha-claro p-4 text-sm text-falha">
            {erro}. Só administradores acessam esta página; se você é admin, confira se a API está no ar.
          </p>
        )}
        <p aria-live="polite" className={aviso ? "rounded-xl bg-grafite-claro px-4 py-3 text-sm text-tinta" : "sr-only"}>
          {aviso}
        </p>

        {painel && <Resumo jobs={painel.jobs} />}

        {rotina && (
          <section aria-labelledby="titulo-rotina" className="rounded-xl border-[1.5px] border-tinta bg-folha p-5 sm:p-6">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div className="min-w-0 flex-1 basis-72">
                <h2 id="titulo-rotina" className="text-xl font-extrabold text-tinta">{rotina.titulo}</h2>
                <p className="mt-1 max-w-prose text-sm text-tinta-2">{rotina.descricao}</p>
              </div>
              <BotaoRodar job={rotina} disparando={disparando} onRodar={rodar} variante="primario" />
            </div>
            <dl className="mt-5 grid gap-4 text-sm sm:grid-cols-3">
              <div>
                <dt className="text-tinta-2">Última</dt>
                <dd className="mt-1">
                  {ultimaRotina ? (
                    <span className="flex flex-col gap-0.5">
                      <StatusTag status={ultimaRotina.status} />
                      <span className="text-tinta-2">{quando(ultimaRotina.inicio)} · {ORIGEM[ultimaRotina.origem] ?? ultimaRotina.origem}</span>
                    </span>
                  ) : "Ainda não rodou"}
                </dd>
              </div>
              <div>
                <dt className="text-tinta-2">Próxima automática</dt>
                <dd className="mt-1 text-tinta">
                  {rotina.em_andamento ? "Rodando agora"
                    : painel?.rotina_devida || !proxima ? "Nos próximos 15 minutos"
                    : proxima.toLocaleString("pt-BR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" })}
                </dd>
              </div>
              <div>
                <dt className="text-tinta-2">Registros novos na última</dt>
                <dd className="num mt-1 text-tinta">
                  {ultimaRotina?.registros != null ? ultimaRotina.registros.toLocaleString("pt-BR") : "—"}
                </dd>
              </div>
            </dl>
            {rotina.em_andamento && <Andamento e={rotina.em_andamento} />}
          </section>
        )}

        {tudo && (
          <section aria-labelledby="titulo-tudo" className="rounded-xl border border-filete bg-folha p-4 sm:p-5">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div className="min-w-0 flex-1 basis-64">
                <h2 id="titulo-tudo" className="font-sans text-base font-semibold text-tinta [font-stretch:100%]">{tudo.titulo}</h2>
                <p className="mt-0.5 max-w-prose text-sm text-tinta-2">{tudo.descricao}</p>
                <p className="mt-2 text-xs text-tinta-2">
                  {tudo.ultima ? <>Última: <StatusInline e={tudo.ultima} /></> : "Ainda não rodou por este painel"}
                </p>
              </div>
              <BotaoRodar job={tudo} disparando={disparando} onRodar={rodar} variante="tudo" />
            </div>
            {tudo.em_andamento && <Andamento e={tudo.em_andamento} />}
          </section>
        )}

        <section aria-labelledby="titulo-partes">
          <h2 id="titulo-partes" className="mb-3 text-2xl font-extrabold tracking-tight text-tinta">Rodar uma parte</h2>
          <ul className="divide-y divide-filete rounded-xl border border-filete bg-folha">
            {demais.map(job => (
              <li key={job.chave} className="p-4 sm:p-5">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0 flex-1 basis-64">
                    <h3 className="font-sans text-base font-semibold text-tinta [font-stretch:100%]">{job.titulo}</h3>
                    <p className="mt-0.5 text-sm text-tinta-2">{job.descricao}</p>
                    <p className="mt-2 text-xs text-tinta-2">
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
                          className="min-h-11 rounded-lg border border-input bg-folha px-3 text-sm text-tinta"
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
          <h2 id="titulo-historico" className="mb-3 text-2xl font-extrabold tracking-tight text-tinta">Histórico</h2>
          {!painel?.historico.length ? (
            <p className="text-sm text-tinta-2">
              Nenhuma execução registrada ainda. A primeira atualização diária começa poucos minutos depois
              que a API sobe.
            </p>
          ) : (
            <div className="overflow-x-auto rounded-xl border border-filete bg-folha">
              <table className="w-full min-w-[640px] text-sm">
                <thead>
                  <tr className="border-b border-filete text-left text-tinta-2">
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
                    <tr key={e.id} className="border-b border-grafite-claro align-top last:border-0">
                      <td className="px-4 py-3 text-tinta">
                        {painel.jobs.find(j => j.chave === e.job)?.titulo ?? e.job}
                        {e.erro && (
                          <details className="mt-1">
                            <summary className="min-h-8 cursor-pointer text-xs font-semibold text-falha">Ver erros</summary>
                            <pre className="mt-1 max-w-md whitespace-pre-wrap break-words text-xs text-tinta-2">{e.erro}</pre>
                          </details>
                        )}
                      </td>
                      <td className="px-4 py-3"><StatusTag status={e.status} /></td>
                      <td className="whitespace-nowrap px-4 py-3 text-tinta-2">{quando(e.inicio)}</td>
                      <td className="whitespace-nowrap px-4 py-3 text-tinta-2">{duracao(e.inicio, e.fim)}</td>
                      <td className="px-4 py-3 text-tinta-2">
                        {ORIGEM[e.origem] ?? e.origem}{e.executor ? ` · ${EXECUTOR[e.executor] ?? e.executor}` : ""}
                      </td>
                      <td className="num px-4 py-3 text-right text-tinta">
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

const ESTILO_BOTAO = {
  primario: "bg-tinta text-folha hover:bg-tinta/90",
  tudo: "bg-marca-texto text-tinta hover:brightness-95",
  parte: "border-[1.5px] border-tinta bg-folha text-tinta hover:bg-grafite-claro",
};

function BotaoRodar({ job, disparando, onRodar, variante = "parte" }: {
  job: Job; disparando: string | null; onRodar: (j: Job) => void; variante?: keyof typeof ESTILO_BOTAO;
}) {
  const rodando = !!job.em_andamento;
  const iniciando = disparando === job.chave;
  return (
    <button
      type="button"
      onClick={() => onRodar(job)}
      disabled={rodando || iniciando}
      className={`inline-flex min-h-11 items-center gap-2 rounded-lg px-4 text-sm font-semibold disabled:cursor-not-allowed disabled:opacity-60 ${ESTILO_BOTAO[variante]}`}
    >
      {rodando || iniciando
        ? <Loader2 size={15} aria-hidden className="motion-safe:animate-spin" />
        : <Play size={15} aria-hidden />}
      {rodando ? "Rodando" : iniciando ? "Iniciando" : "Rodar agora"}
    </button>
  );
}

/** Quantas partes terminaram bem, estão rodando ou falharam na última execução (prancha "4 · Admin"). */
function Resumo({ jobs }: { jobs: Job[] }) {
  const ok = jobs.filter(j => j.ultima?.status === "sucesso" && !j.em_andamento).length;
  const rodando = jobs.filter(j => j.em_andamento).length;
  const falhou = jobs.filter(j => !j.em_andamento && ["erro", "parcial", "interrompido"].includes(j.ultima?.status ?? "")).length;
  const itens = [
    { n: ok, rotulo: ok === 1 ? "concluída" : "concluídas" },
    { n: rodando, rotulo: "rodando" },
    { n: falhou, rotulo: "com erro" },
  ];
  return (
    <dl aria-label="Resumo da última execução de cada parte" className="grid max-w-md grid-cols-3 gap-2">
      {itens.map(i => (
        <div key={i.rotulo} className="flex flex-col-reverse rounded-xl border border-filete bg-folha p-3">
          <dt className="text-xs text-tinta-2">{i.rotulo}</dt>
          <dd className="num text-2xl font-semibold text-tinta">{i.n}</dd>
        </div>
      ))}
    </dl>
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
    <div className="mt-4 rounded-lg bg-grafite-claro px-4 py-3 text-sm" aria-live="polite">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <StatusTag status={e.status} />
        <span className="text-xs text-tinta-2">
          {EXECUTOR[e.executor ?? ""] ? `No ${EXECUTOR[e.executor!].toLowerCase()} · ` : ""}há {duracao(e.inicio, null)}
        </span>
      </div>
      {e.progresso && <p className="mt-1 text-tinta">{e.progresso}</p>}
    </div>
  );
}
