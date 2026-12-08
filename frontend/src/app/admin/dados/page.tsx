"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowLeft, RefreshCw, TriangleAlert } from "lucide-react";
import { Navbar } from "@/components/navbar";
import { Footer } from "@/components/footer";
import { Estado, type TipoEstado } from "@/components/ui/estado";
import { Numero } from "@/components/ui/numero";
import { useAuth } from "@/lib/auth";
import { fetchCoberturaDados } from "@/lib/api";
import { nomeCargo } from "@/lib/cargos";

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

const UFS = ["AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA", "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO"];

// Verde e vermelho só no admin: são o estado do sistema, não de pessoas
const STATUS: Record<string, { rotulo: string; tipo: TipoEstado }> = {
  na_fila: { rotulo: "Na fila", tipo: "atualizando" },
  executando: { rotulo: "Rodando", tipo: "rodando" },
  sucesso: { rotulo: "Concluído", tipo: "concluido" },
  parcial: { rotulo: "Concluído com erros", tipo: "com-erros" },
  erro: { rotulo: "Falhou", tipo: "falhou" },
  interrompido: { rotulo: "Interrompido", tipo: "com-erros" },
};

const fmt = (n: number) => n.toLocaleString("pt-BR");
const pct = (n: number) => n.toLocaleString("pt-BR", { maximumFractionDigits: 1 }) + "%";
const rotulo = (nome: string) => {
  const t = nome.replaceAll("_", " ");
  return t.charAt(0).toUpperCase() + t.slice(1);
};
const dt = (value: string | null) =>
  value ? new Date(value).toLocaleString("pt-BR", { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" }) : "Não registrado";

const CARTAO = "rounded-xl border border-filete bg-folha p-5";
const TITULO = "mb-4 font-sans text-lg font-semibold text-tinta [font-stretch:100%]";

function Metrica({ rotulo, valor, nota }: { rotulo: string; valor: string; nota?: string }) {
  return (
    <div className="flex flex-col rounded-xl border border-filete bg-folha p-4">
      <dt className="order-2 text-sm text-tinta-2">{rotulo}</dt>
      <dd className="num order-1 text-[28px] font-semibold leading-tight text-tinta">
        <Numero>{valor}</Numero>
      </dd>
      {nota && <dd className="order-3 mt-1 text-xs text-tinta-2">{nota}</dd>}
    </div>
  );
}

export default function PainelDados() {
  const { token, isAuthenticated, pronto } = useAuth();
  const router = useRouter();
  const [uf, setUf] = useState("");
  const [dados, setDados] = useState<Cobertura | null>(null);
  const [versao, setVersao] = useState(0);
  // Carregando enquanto a última resposta não for deste pedido (token, UF e clique em Atualizar);
  // o erro vale só para o pedido que falhou
  const chave = `${token}|${uf}|${versao}`;
  const [carregado, setCarregado] = useState<{ chave: string; erro: string } | null>(null);
  const loading = carregado?.chave !== chave;
  const erro = loading ? "" : (carregado?.erro ?? "");

  useEffect(() => {
    if (pronto && !isAuthenticated) router.push("/login");
  }, [pronto, isAuthenticated, router]);

  useEffect(() => {
    if (!token || !isAuthenticated) return;
    let ativo = true;
    const atual = `${token}|${uf}|${versao}`;
    fetchCoberturaDados(token, uf || undefined)
      .then((res: Cobertura) => {
        if (!ativo) return;
        setDados(res);
        setCarregado({ chave: atual, erro: "" });
      })
      .catch((e: unknown) => {
        if (!ativo) return;
        setDados(null);
        setCarregado({
          chave: atual,
          erro: e instanceof Error ? e.message : "Não foi possível carregar a auditoria.",
        });
      });
    return () => { ativo = false; };
  }, [token, isAuthenticated, uf, versao]);

  if (!isAuthenticated || !token) return null;

  const contagem = dados
    ? uf
      ? dados.por_municipio.map(m => ({ nome: m.municipio, total: m.total }))
      : dados.por_estado.map(e => ({ nome: e.uf, total: e.total }))
    : [];

  return (
    <>
      <Navbar />
      <main className="mx-auto max-w-5xl space-y-8 px-4 pb-16 pt-6">
        <header className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <Link href="/admin" className="inline-flex min-h-11 items-center gap-1 text-sm font-semibold text-azul-doc">
              <ArrowLeft size={15} aria-hidden /> Administração
            </Link>
            <h1 className="text-[32px] font-extrabold leading-tight tracking-tight text-tinta">Cobertura e qualidade dos dados</h1>
            <p className="mt-1 max-w-prose text-sm text-tinta-2">
              Quanto da base já está preenchido e o que precisa de revisão. É uma auditoria dos dados, não uma avaliação dos parlamentares.
            </p>
          </div>
          <button
            type="button"
            onClick={() => setVersao(v => v + 1)}
            disabled={loading}
            className="inline-flex min-h-11 items-center gap-2 rounded-lg border-[1.5px] border-tinta bg-folha px-4 text-sm font-semibold text-tinta hover:bg-grafite-claro disabled:opacity-60"
          >
            <RefreshCw size={16} aria-hidden className={loading ? "motion-safe:animate-spin" : undefined} /> Atualizar
          </button>
        </header>

        <div className="flex flex-wrap items-center gap-3">
          <label htmlFor="uf-cobertura" className="text-sm font-semibold text-tinta">Estado</label>
          <select
            id="uf-cobertura"
            value={uf}
            onChange={e => setUf(e.target.value)}
            className="min-h-11 rounded-lg border-[1.5px] border-input bg-folha px-3 text-sm text-tinta"
          >
            <option value="">Brasil inteiro</option>
            {Array.from(new Set([...(dados?.por_estado.map(e => e.uf) || []), ...UFS]))
              .filter(x => x !== "?").sort().map(s => <option key={s} value={s}>{s}</option>)}
          </select>
        </div>

        {loading && <p className="text-sm text-tinta-2" aria-live="polite">Contando os dados no banco…</p>}
        {erro && (
          <p role="alert" className="rounded-xl border border-falha bg-falha-claro p-4 text-sm text-falha">
            {erro}. Confira se a migração do banco rodou e se a conta é de administrador.
          </p>
        )}

        {dados && !loading && (
          <>
            <dl className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <Metrica rotulo="Perfis cadastrados" valor={fmt(dados.total)} />
              <Metrica rotulo="Com identificação completa" valor={pct(dados.pct_completos)} nota={dados.criterio_completo} />
              <Metrica rotulo="Sem foto" valor={fmt(dados.problemas.sem_foto)} />
              <Metrica rotulo="Sem ID oficial" valor={fmt(dados.problemas.sem_id_oficial)} />
            </dl>

            <section aria-labelledby="t-cargo" className={CARTAO}>
              <h2 id="t-cargo" className={TITULO}>Por cargo</h2>
              <div className="-mx-5 overflow-x-auto px-5">
                <table className="w-full min-w-[520px] text-sm">
                  <thead>
                    <tr className="border-b border-filete text-left text-xs text-tinta-2">
                      <th className="pb-2 font-semibold">Cargo</th>
                      <th className="pb-2 text-right font-semibold">Perfis</th>
                      <th className="pb-2 text-right font-semibold">Com foto</th>
                      <th className="pb-2 text-right font-semibold">Com ID oficial</th>
                      <th className="pb-2 text-right font-semibold">Completos</th>
                    </tr>
                  </thead>
                  <tbody className="num">
                    {dados.por_cargo.map(c => (
                      <tr key={c.cargo} className="border-b border-grafite-claro last:border-b-0">
                        <td className="py-2.5 font-sans text-tinta">{nomeCargo(c.cargo)}</td>
                        <td className="text-right text-tinta">{fmt(c.total)}</td>
                        <td className="text-right text-tinta">{fmt(c.com_foto)}</td>
                        <td className="text-right text-tinta">{fmt(c.com_id_oficial)}</td>
                        <td className="text-right font-semibold text-tinta"><Numero>{pct(c.pct_completos)}</Numero></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>

            <div className="grid gap-4 lg:grid-cols-2">
              <section aria-labelledby="t-campos" className={CARTAO}>
                <h2 id="t-campos" className={TITULO}>Preenchimento por campo</h2>
                <ul className="space-y-3">
                  {Object.entries(dados.campos_preenchidos).map(([nome, n]) => {
                    const p = dados.total ? (n / dados.total) * 100 : 0;
                    return (
                      <li key={nome}>
                        <div className="mb-1 flex justify-between gap-3 text-sm">
                          <span className="text-tinta">{rotulo(nome)}</span>
                          <span className="num text-tinta-2"><Numero>{pct(p)}</Numero></span>
                        </div>
                        <div className="h-2 overflow-hidden rounded-full bg-grafite-claro" aria-hidden>
                          <div className="h-full rounded-full bg-azul-doc" style={{ width: `${p}%` }} />
                        </div>
                      </li>
                    );
                  })}
                </ul>
              </section>

              <section aria-labelledby="t-conteudos" className={CARTAO}>
                <h2 id="t-conteudos" className={TITULO}>Dados ligados aos perfis</h2>
                <ul>
                  {Object.entries(dados.conteudos).map(([nome, v]) => (
                    <li key={nome} className="flex items-baseline justify-between gap-3 border-b border-grafite-claro py-2 text-sm last:border-b-0">
                      <span className="text-tinta">{rotulo(nome)}</span>
                      <span className="num text-right text-tinta-2">
                        <span className="font-semibold text-tinta">{fmt(v.registros)}</span> em {fmt(v.politicos)} perfis
                      </span>
                    </li>
                  ))}
                </ul>
              </section>
            </div>

            <div className="grid gap-4 lg:grid-cols-2">
              <section aria-labelledby="t-revisao" className="rounded-xl border-[1.5px] border-tinta bg-folha p-5">
                <h2 id="t-revisao" className={`${TITULO} flex items-center gap-2`}>
                  <TriangleAlert size={18} aria-hidden /> Para revisar
                </h2>
                <dl className="space-y-2 text-sm">
                  {[
                    ["Mandatos com data de término vencida", dados.problemas.mandato_vencido],
                    ["Financiamento zerado com bens declarados", dados.problemas.financeiro_zero_suspeito],
                    ["Possíveis homônimos ou duplicados", dados.problemas.possiveis_duplicatas.length],
                  ].map(([r, n]) => (
                    <div key={r as string} className="flex items-baseline justify-between gap-3">
                      <dt className="text-tinta">{r}</dt>
                      <dd className="num font-semibold text-tinta">{fmt(n as number)}</dd>
                    </div>
                  ))}
                </dl>
                {dados.problemas.possiveis_duplicatas.length > 0 && (
                  <>
                    <p className="mt-4 text-xs text-tinta-2">Até 50 grupos. Não apague sem conferir: pode ser homônimo de verdade.</p>
                    <ul className="mt-2 max-h-48 space-y-1 overflow-y-auto text-xs text-tinta">
                      {dados.problemas.possiveis_duplicatas.map((d, i) => (
                        <li key={i}>
                          {d.nome} · {nomeCargo(d.cargo)} · {d.uf}/{d.municipio || "—"} · <span className="num">{d.ocorrencias}</span> vezes
                        </li>
                      ))}
                    </ul>
                  </>
                )}
              </section>

              <section aria-labelledby="t-contagem" className={CARTAO}>
                <h2 id="t-contagem" className={TITULO}>Perfis por {uf ? "município" : "estado"}</h2>
                <ul className="max-h-80 overflow-auto">
                  {contagem.map(x => (
                    <li key={x.nome} className="flex justify-between gap-3 border-b border-grafite-claro py-1.5 text-sm last:border-b-0">
                      <span className="text-tinta">{x.nome}</span>
                      <span className="num text-tinta">{fmt(x.total)}</span>
                    </li>
                  ))}
                </ul>
              </section>
            </div>

            <section aria-labelledby="t-sync" className={CARTAO}>
              <div className="flex flex-wrap items-baseline justify-between gap-2">
                <h2 id="t-sync" className="font-sans text-lg font-semibold text-tinta [font-stretch:100%]">Últimas sincronizações</h2>
                <Link href="/admin/sincronizacao" className="inline-flex min-h-11 items-center text-sm font-semibold text-azul-doc underline underline-offset-2">
                  Abrir sincronização
                </Link>
              </div>
              <p className="mb-4 text-xs text-tinta-2">
                O histórico começou a ser guardado depois da implantação: fonte sem registro não quer dizer que nunca foi atualizada.
              </p>
              {dados.sincronizacoes.length === 0 ? (
                <p className="text-sm text-tinta-2">Nenhuma execução registrada ainda.</p>
              ) : (
                <div className="-mx-5 overflow-x-auto px-5">
                  <table className="w-full min-w-[560px] text-sm">
                    <thead>
                      <tr className="border-b border-filete text-left text-xs text-tinta-2">
                        <th className="pb-2 font-semibold">Fonte</th>
                        <th className="pb-2 font-semibold">Resultado</th>
                        <th className="pb-2 font-semibold">Última tentativa</th>
                        <th className="pb-2 font-semibold">Erro</th>
                      </tr>
                    </thead>
                    <tbody>
                      {dados.sincronizacoes.map(s => {
                        const st = STATUS[s.status] ?? { rotulo: s.status, tipo: "atualizando" as const };
                        return (
                          <tr key={s.fonte} className="border-b border-grafite-claro align-top last:border-b-0">
                            <td className="py-2.5 text-tinta">{s.fonte}</td>
                            <td className="py-2.5"><Estado tipo={st.tipo} pequeno>{st.rotulo}</Estado></td>
                            <td className="num whitespace-nowrap py-2.5 text-tinta">{dt(s.inicio)}</td>
                            <td className="py-2.5 text-xs text-falha">{s.erro || <span className="text-tinta-2">—</span>}</td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          </>
        )}
      </main>
      <Footer />
    </>
  );
}
