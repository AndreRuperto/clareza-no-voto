"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AlertTriangle, ArrowLeft, Database, RefreshCw, ShieldCheck } from "lucide-react";
import { Navbar } from "@/components/navbar";
import { useAuth } from "@/lib/auth";
import { fetchCoberturaDados } from "@/lib/api";

interface Cargo {
  cargo: string;
  total: number;
  completos: number;
  pct_completos: number;
  com_foto: number;
  com_id_oficial: number;
}
interface Sync {
  fonte: string;
  origem: string;
  status: string;
  registros: number | null;
  inicio: string;
  fim: string | null;
  erro: string | null;
}
interface Cobertura {
  total: number;
  completos: number;
  pct_completos: number;
  criterio_completo: string;
  por_cargo: Cargo[];
  por_estado: { uf: string; total: number }[];
  por_municipio: { municipio: string; total: number }[];
  campos_preenchidos: Record<string, number>;
  conteudos: Record<string, { registros: number; politicos: number }>;
  problemas: {
    sem_foto: number;
    sem_id_oficial: number;
    mandato_vencido: number;
    financeiro_zero_suspeito: number;
    possiveis_duplicatas: {
      nome: string;
      cargo: string;
      uf: string;
      municipio: string;
      ocorrencias: number;
    }[];
  };
  sincronizacoes: Sync[];
}

const fmt = (n: number) => n.toLocaleString("pt-BR");
const pct = (n: number) => n.toLocaleString("pt-BR", { maximumFractionDigits: 1 }) + "%";
const cargoLabel = (value: string) => value.replaceAll("_", " ").replace(/\b\w/g, c => c.toUpperCase());
const dt = (value: string | null) => value ? new Date(value).toLocaleString("pt-BR") : "Não registrado";

function Metric({ label, value, note }: { label: string; value: string; note?: string }) {
  return (
    <div className="rounded-xl border border-border bg-card p-5">
      <div className="text-xs uppercase tracking-wide text-muted-foreground">{label}</div>
      <div className="mt-2 text-3xl font-bold text-foreground tabular-nums">{value}</div>
      {note && <p className="mt-2 text-xs text-muted-foreground">{note}</p>}
    </div>
  );
}

export default function PainelDados() {
  const { token, isAuthenticated, pronto } = useAuth();
  const router = useRouter();
  const [uf, setUf] = useState("");
  const [dados, setDados] = useState<Cobertura | null>(null);
  const [loading, setLoading] = useState(true);
  const [erro, setErro] = useState("");
  const [versao, setVersao] = useState(0);

  useEffect(() => {
    if (pronto && !isAuthenticated) router.push("/login");
  }, [pronto, isAuthenticated, router]);

  useEffect(() => {
    if (!token || !isAuthenticated) return;
    let ativo = true;
    setLoading(true);
    setErro("");
    fetchCoberturaDados(token, uf || undefined)
      .then((res: Cobertura) => {
        if (ativo) setDados(res);
      })
      .catch((e: unknown) => {
        if (ativo) {
          setDados(null);
          setErro(e instanceof Error ? e.message : "Não foi possível carregar a auditoria.");
        }
      })
      .finally(() => { if (ativo) setLoading(false); });
    return () => { ativo = false; };
  }, [token, isAuthenticated, uf, versao]);

  if (!isAuthenticated || !token) return null;

  return (
    <>
      <Navbar />
      <main className="mx-auto max-w-6xl px-4 py-8 space-y-7">
        <header className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <Link href="/admin" className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground mb-3">
              <ArrowLeft size={15} /> Administração
            </Link>
            <h1 className="text-2xl font-bold text-foreground flex items-center gap-2">
              <Database size={24} /> Cobertura e qualidade dos dados
            </h1>
            <p className="text-sm text-muted-foreground mt-1">
              Auditoria factual da base; não é classificação ou avaliação dos políticos.
            </p>
          </div>
          <button
            type="button"
            onClick={() => setVersao(v => v + 1)}
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-lg bg-civic-blue px-4 py-2 text-white text-sm disabled:opacity-50"
          >
            <RefreshCw size={15} /> Atualizar
          </button>
        </header>

        <div className="flex items-center gap-3">
          <label htmlFor="uf-cobertura" className="text-sm font-medium text-foreground">Estado</label>
          <select
            id="uf-cobertura"
            value={uf}
            onChange={e => setUf(e.target.value)}
            className="rounded-lg border border-border bg-card px-3 py-2 text-sm text-foreground"
          >
            <option value="">Todos os estados</option>
            {Array.from(new Set([...(dados?.por_estado.map(e => e.uf) || []),
              "AC","AL","AP","AM","BA","CE","DF","ES","GO","MA","MT","MS","MG","PA","PB","PR","PE","PI","RJ","RN","RS","RO","RR","SC","SP","SE","TO"
            ])).filter(x => x !== "?").sort().map(s => <option key={s} value={s}>{s}</option>)}
          </select>
          <span className="text-xs text-muted-foreground">{uf ? "Filtrando a UF selecionada" : "Brasil inteiro"}</span>
        </div>

        {loading && <p className="text-sm text-muted-foreground animate-pulse">Calculando indicadores no banco…</p>}
        {erro && <p role="alert" className="rounded-lg border border-civic-red p-4 text-sm text-civic-red">
          {erro} — confira a migração Alembic e as permissões de administrador.
        </p>}

        {dados && !loading && (
          <>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <Metric label="Perfis cadastrados" value={fmt(dados.total)} note="Contagem real no banco" />
              <Metric label="Identificação completa" value={pct(dados.pct_completos)} note={dados.criterio_completo} />
              <Metric label="Sem foto" value={fmt(dados.problemas.sem_foto)} />
              <Metric label="Sem ID oficial" value={fmt(dados.problemas.sem_id_oficial)} />
            </div>

            <section className="rounded-xl border border-border bg-card p-5">
              <h2 className="font-semibold text-lg mb-4">Cobertura por cargo</h2>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead><tr className="border-b border-border text-left text-muted-foreground">
                    <th className="pb-3">Cargo</th><th className="pb-3 text-right">Perfis</th>
                    <th className="pb-3 text-right">Com foto</th><th className="pb-3 text-right">Com ID oficial</th>
                    <th className="pb-3 text-right">Identificação completa</th>
                  </tr></thead>
                  <tbody>{dados.por_cargo.map(c => (
                    <tr key={c.cargo} className="border-b border-border/50">
                      <td className="py-3">{cargoLabel(c.cargo)}</td>
                      <td className="text-right tabular-nums">{fmt(c.total)}</td>
                      <td className="text-right tabular-nums">{fmt(c.com_foto)}</td>
                      <td className="text-right tabular-nums">{fmt(c.com_id_oficial)}</td>
                      <td className="text-right tabular-nums">{pct(c.pct_completos)}</td>
                    </tr>
                  ))}</tbody>
                </table>
              </div>
            </section>

            <div className="grid gap-4 lg:grid-cols-2">
              <section className="rounded-xl border border-border bg-card p-5">
                <h2 className="font-semibold text-lg mb-4">Registros de dados vinculados</h2>
                <div className="space-y-3">
                  {Object.entries(dados.conteudos).map(([nome, valores]) => (
                    <div key={nome} className="flex items-center justify-between gap-3 border-b border-border/40 pb-2 text-sm">
                      <span className="capitalize">{nome.replaceAll("_", " ")}</span>
                      <span className="text-muted-foreground tabular-nums">
                        {fmt(valores.registros)} registros · {fmt(valores.politicos)} perfis
                      </span>
                    </div>
                  ))}
                </div>
              </section>
              <section className="rounded-xl border border-border bg-card p-5">
                <h2 className="font-semibold text-lg mb-4 flex items-center gap-2">
                  <AlertTriangle size={18} /> Alertas para revisão
                </h2>
                <div className="space-y-3 text-sm">
                  <p>Mandatos com data de término vencida: <strong>{fmt(dados.problemas.mandato_vencido)}</strong></p>
                  <p>Financiamentos com receitas/despesas zeradas e bens positivos: <strong>{fmt(dados.problemas.financeiro_zero_suspeito)}</strong></p>
                  <p>Grupos de possíveis homônimos/duplicações: <strong>{fmt(dados.problemas.possiveis_duplicatas.length)}</strong>
                    <span className="block text-xs text-muted-foreground">Mostrados até 50 grupos; não eliminar sem validação.</span>
                  </p>
                  <div className="max-h-48 overflow-y-auto space-y-1 text-xs text-muted-foreground">
                    {dados.problemas.possiveis_duplicatas.map((d, i) => (
                      <p key={i}>{d.nome} · {d.cargo} · {d.uf}/{d.municipio || "—"} · {d.ocorrencias} ocorrências</p>
                    ))}
                  </div>
                </div>
              </section>
            </div>

            <div className="grid gap-4 lg:grid-cols-2">
              <section className="rounded-xl border border-border bg-card p-5">
                <h2 className="font-semibold text-lg mb-4">Contagem por {uf ? "município" : "UF"}</h2>
                <div className="max-h-80 overflow-auto space-y-2">
                  {(uf ? dados.por_municipio.map(m => ({ nome: m.municipio, total: m.total }))
                    : dados.por_estado.map(e => ({ nome: e.uf, total: e.total }))).map(x => (
                    <div key={x.nome} className="flex justify-between border-b border-border/40 pb-1 text-sm">
                      <span>{x.nome}</span><span className="tabular-nums">{fmt(x.total)}</span>
                    </div>
                  ))}
                </div>
              </section>
              <section className="rounded-xl border border-border bg-card p-5">
                <h2 className="font-semibold text-lg mb-4 flex items-center gap-2">
                  <ShieldCheck size={18} /> Preenchimento por campo
                </h2>
                {Object.entries(dados.campos_preenchidos).map(([nome, n]) => (
                  <div key={nome} className="mb-3">
                    <div className="flex justify-between text-xs mb-1">
                      <span className="capitalize">{nome.replaceAll("_", " ")}</span>
                      <span>{fmt(n)} / {fmt(dados.total)}</span>
                    </div>
                    <div className="h-2 rounded-full bg-muted overflow-hidden">
                      <div className="h-full bg-civic-blue rounded-full" style={{ width: `${dados.total ? (n / dados.total) * 100 : 0}%` }} />
                    </div>
                  </div>
                ))}
              </section>
            </div>

            <section className="rounded-xl border border-border bg-card p-5">
              <div className="flex flex-wrap items-baseline justify-between gap-2">
                <h2 className="font-semibold text-lg mb-1">Últimas sincronizações registradas</h2>
                <Link href="/admin/sincronizacao" className="text-sm text-civic-blue-light dark:text-civic-blue underline underline-offset-2">
                  Rodar sincronização
                </Link>
              </div>
              <p className="text-xs text-muted-foreground mb-4">
                Registros começam após a implantação do histórico. Ausência de log não prova que uma fonte nunca foi atualizada.
              </p>
              {dados.sincronizacoes.length === 0 ? (
                <p className="text-sm text-muted-foreground">Nenhuma execução registrada ainda.</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead><tr className="border-b border-border text-left text-muted-foreground">
                      <th className="pb-3">Fonte</th><th className="pb-3">Resultado</th>
                      <th className="pb-3">Última tentativa</th><th className="pb-3">Erro</th>
                    </tr></thead>
                    <tbody>{dados.sincronizacoes.map(s => (
                      <tr key={s.fonte} className="border-b border-border/40">
                        <td className="py-3">{s.fonte}</td>
                        <td className="py-3">{s.status}</td>
                        <td className="py-3 whitespace-nowrap">{dt(s.inicio)}</td>
                        <td className="py-3 text-civic-red text-xs">{s.erro || "—"}</td>
                      </tr>
                    ))}</tbody>
                  </table>
                </div>
              )}
            </section>
          </>
        )}
      </main>
    </>
  );
}
