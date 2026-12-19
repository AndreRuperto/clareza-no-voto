"use client";

import { useEffect, useState } from "react";
import { EmptyState } from "@/components/empty-state";
import { Receipt, AlertTriangle, FileText, ChevronLeft, ChevronRight } from "lucide-react";
import { fetchGastos, type Pagina } from "@/lib/api";
import { FalhaConsulta } from "@/components/falha-consulta";

const POR_PAGINA = 50;

interface Gasto {
  id: number;
  data: string;
  valor: number;
  categoria: string;
  fornecedor: string;
  flag_atipico?: boolean;
  documento_url?: string | null;
  ano_competencia?: number | null;
  data_suspeita?: boolean;
}

interface ResumoGastos {
  quantidade: number;
  valor_total: number;
  mediana: number | null;
  meses_com_gasto: number;
  por_categoria: { categoria: string | null; valor: number }[];
}

const reais = (v: number) =>
  v.toLocaleString("pt-BR", { style: "currency", currency: "BRL", minimumFractionDigits: 2, maximumFractionDigits: 2 });

/** "PASSAGEM AÉREA - SIGEPA" → "Passagem aérea" (sem o ponto final da Câmara); mantém siglas curtas como estão. */
export function nomeCategoria(cat: string): string {
  const limpo = cat.replace(/\s*-\s*(SIGEPA|RPA|RRF)\s*$/i, "").trim().replace(/\.$/, "");
  if (limpo !== limpo.toUpperCase()) return limpo;
  const minusculo = limpo.toLocaleLowerCase("pt-BR");
  return minusculo.charAt(0).toLocaleUpperCase("pt-BR") + minusculo.slice(1);
}

const dataBr = (d: string) => d.split("-").reverse().join("/");

/** Data como a fonte publicou; quando não combina com o ano da despesa, avisa e diz o ano que vale. */
function DataGasto({ g, vazio }: { g: Gasto; vazio: string }) {
  if (!g.data) return <>{vazio}</>;
  if (!g.data_suspeita) return <>{dataBr(g.data)}</>;
  return (
    <span className="inline-flex flex-wrap items-center gap-1">
      <span className="line-through decoration-muted-foreground/60">{dataBr(g.data)}</span>
      <span
        title={`O Senado publicou a data ${dataBr(g.data)}, que não combina com a despesa. Ela foi lançada em ${g.ano_competencia}, e é nesse ano que ela conta.`}
        className="rounded-full border border-muted/60 px-1.5 py-0.5 text-[11px] font-semibold text-foreground"
      >
        Data errada na fonte · conta em {g.ano_competencia}
      </span>
    </span>
  );
}

export function TabGastos({ politicoId }: { politicoId: number }) {
  const [pagina, setPagina] = useState(1);
  const [data, setData] = useState<Pagina<Gasto, ResumoGastos> | null>(null);
  const [tentativa, setTentativa] = useState(0);
  // Carregando enquanto a última resposta não for desta página; o erro vale só para ela
  const chave = `${politicoId}:${pagina}:${tentativa}`;
  const [carregado, setCarregado] = useState<{ chave: string; erro: boolean } | null>(null);
  const loading = carregado?.chave !== chave;
  const erro = !loading && carregado?.erro === true;

  useEffect(() => {
    let ativo = true;
    const atual = `${politicoId}:${pagina}:${tentativa}`;
    fetchGastos(politicoId, pagina, POR_PAGINA)
      .then((d) => {
        if (!ativo) return;
        setData(d);
        setCarregado({ chave: atual, erro: false });
      })
      .catch(() => { if (ativo) setCarregado({ chave: atual, erro: true }); });
    return () => { ativo = false; };
  }, [politicoId, pagina, tentativa]);

  if (loading && !data)
    return (
      <div className="py-12 text-center text-muted-foreground animate-pulse-soft">
        Carregando gastos...
      </div>
    );

  // A página pedida falhou: os itens guardados são de outra página (ou de outro parlamentar), não mostra
  if (erro)
    return (
      <FalhaConsulta
        texto="Os gastos desta página não responderam. Isso não quer dizer que não haja despesas."
        onTentar={() => setTentativa((t) => t + 1)}
      />
    );

  if (!data || data.total === 0)
    return (
      <EmptyState
        icon={Receipt}
        title="Nenhum gasto registrado"
        description="Ainda não há gastos da cota registrados para este parlamentar."
      />
    );

  const { resumo } = data;
  const monthlyAvg = resumo.valor_total / (resumo.meses_com_gasto || 1);
  const categories: [string, number][] = resumo.por_categoria.map((c) => [
    c.categoria ? nomeCategoria(c.categoria) : "Outros",
    c.valor,
  ]);
  const maxCatValue = categories.length > 0 ? categories[0][1] : 1;
  const totalPaginas = Math.ceil(data.total / POR_PAGINA);
  const inteiro = new Intl.NumberFormat("pt-BR");

  return (
    <div className="space-y-6">
      {/* Resumo de todos os gastos, não só da página */}
      <div className="rounded-xl border border-muted/40 bg-card p-5">
        <p className="text-sm text-muted-foreground">Total da cota registrado</p>
        <p className="text-3xl font-extrabold tracking-tight text-foreground tabular-nums">
          {reais(resumo.valor_total)}
        </p>
        <dl className="mt-3 grid grid-cols-1 gap-2 text-sm sm:grid-cols-3">
          <div>
            <dt className="text-muted-foreground">Despesas</dt>
            <dd className="font-semibold text-foreground tabular-nums">{inteiro.format(resumo.quantidade)}</dd>
          </div>
          <div>
            <dt className="text-muted-foreground">Mediana por despesa</dt>
            <dd className="font-semibold text-foreground tabular-nums whitespace-nowrap">
              {resumo.mediana != null ? reais(resumo.mediana) : "—"}
            </dd>
          </div>
          <div>
            <dt className="text-muted-foreground">Média por mês com gasto</dt>
            <dd className="font-semibold text-foreground tabular-nums whitespace-nowrap">{reais(monthlyAvg)}</dd>
          </div>
        </dl>
      </div>

      {/* Category breakdown with visual bars */}
      {categories.length > 1 && (
        <div className="rounded-xl border border-muted/40 bg-card p-5">
          <h3 className="text-sm font-semibold text-muted-foreground mb-4">
            Gastos por categoria
          </h3>
          <div className="space-y-3">
            {categories.map(([cat, val]) => (
              <div key={cat} className="space-y-1">
                <div className="flex items-center justify-between text-sm">
                  <span className="text-foreground font-medium truncate mr-3" title={cat}>
                    {cat}
                  </span>
                  <span className="text-muted-foreground tabular-nums shrink-0 whitespace-nowrap">
                    {reais(val)}
                  </span>
                </div>
                <div className="h-3 bg-muted/30 rounded-full overflow-hidden">
                  <div
                    className={`h-full rounded-full transition-all duration-700 ease-out bg-azul-doc`}
                    style={{ width: `${(val / maxCatValue) * 100}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Celular: uma despesa por cartão (a tabela de 5 colunas cortava o valor a 375 px) */}
      <ul aria-label="Despesas" className="sm:hidden divide-y divide-muted/30 rounded-xl border border-muted/40 bg-card">
        {data.itens.map((g) => (
          <li key={g.id} className={`p-4 ${g.flag_atipico ? "bg-marca-texto-claro" : ""}`}>
            <div className="flex items-start justify-between gap-3">
              <p className="min-w-0 font-medium text-foreground">
                {g.categoria ? nomeCategoria(g.categoria) : "Sem categoria"}
              </p>
              <p className={`shrink-0 tabular-nums whitespace-nowrap ${g.flag_atipico ? "font-bold" : "font-semibold"}`}>
                {reais(g.valor)}
              </p>
            </div>
            <p className="mt-0.5 break-words text-sm text-muted-foreground">{g.fornecedor || "Fornecedor não informado"}</p>
            <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted-foreground">
              <span className="tabular-nums"><DataGasto g={g} vazio="Sem data" /></span>
              {g.flag_atipico && (
                <span className="inline-flex items-center gap-1 rounded-full bg-marca-texto px-1.5 py-0.5 font-semibold text-tinta">
                  <AlertTriangle aria-hidden className="size-3" />
                  Fora do padrão
                </span>
              )}
              {g.documento_url && (
                <a
                  href={g.documento_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  aria-label={`Nota fiscal de ${g.fornecedor || "fornecedor"} em PDF (abre em outra aba)`}
                  className="inline-flex min-h-6 items-center gap-1 font-semibold text-azul-doc hover:underline"
                >
                  <FileText aria-hidden className="size-3.5" />
                  Nota em PDF
                </a>
              )}
            </div>
          </li>
        ))}
      </ul>

      {/* Telas maiores: tabela */}
      <div className="hidden sm:block rounded-xl border border-muted/40 bg-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-muted/40 text-left text-muted-foreground text-xs uppercase tracking-wider">
                <th className="py-3 px-4">Data</th>
                <th className="py-3 px-4">Categoria</th>
                <th className="py-3 px-4">Fornecedor</th>
                <th className="py-3 px-4 text-right">Valor</th>
                <th className="py-3 px-4 text-right">Nota</th>
              </tr>
            </thead>
            <tbody>
              {data.itens.map((g, i) => (
                <tr
                  key={g.id}
                  className={`border-b border-muted/20 transition-colors hover:bg-muted/10 ${
                    i % 2 === 0 ? "bg-transparent" : "bg-muted/5"
                  } ${g.flag_atipico ? "bg-marca-texto-claro" : ""}`}
                >
                  <td className="py-2.5 px-4 tabular-nums text-muted-foreground"><DataGasto g={g} vazio="-" /></td>
                  <td className="py-2.5 px-4">{g.categoria ? nomeCategoria(g.categoria) : "-"}</td>
                  <td className="py-2.5 px-4 text-muted-foreground">{g.fornecedor || "-"}</td>
                  <td className={`py-2.5 px-4 text-right tabular-nums whitespace-nowrap ${g.flag_atipico ? "font-semibold" : ""}`}>
                    {g.flag_atipico && (
                      <span className="mr-1.5 inline-flex items-center gap-1 rounded-full bg-marca-texto px-1.5 py-0.5 align-middle text-[11px] font-semibold text-tinta">
                        <AlertTriangle aria-hidden className="size-3" />
                        Fora do padrão
                      </span>
                    )}
                    {reais(g.valor)}
                  </td>
                  <td className="py-2.5 px-4 text-right">
                    {g.documento_url ? (
                      <a
                        href={g.documento_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        aria-label={`Nota fiscal de ${g.fornecedor || "fornecedor"} em PDF (abre em outra aba)`}
                        className="inline-flex items-center gap-1 font-semibold text-azul-doc hover:underline"
                      >
                        <FileText aria-hidden className="size-3.5" />
                        PDF
                      </a>
                    ) : (
                      <span className="text-muted-foreground" aria-label="Sem nota digitalizada">—</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {totalPaginas > 1 && (
        <nav aria-label="Páginas de gastos" className="flex items-center justify-center gap-2">
          <button
            onClick={() => setPagina((p) => Math.max(1, p - 1))}
            disabled={pagina === 1 || loading}
            className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg text-sm font-medium border border-muted/40 hover:bg-muted/20 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
          >
            <ChevronLeft aria-hidden className="w-4 h-4" />
            Anterior
          </button>
          <span className="text-sm text-muted-foreground tabular-nums px-3">
            {pagina} de {totalPaginas}
          </span>
          <button
            onClick={() => setPagina((p) => Math.min(totalPaginas, p + 1))}
            disabled={pagina === totalPaginas || loading}
            className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg text-sm font-medium border border-muted/40 hover:bg-muted/20 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
          >
            Próxima
            <ChevronRight aria-hidden className="w-4 h-4" />
          </button>
        </nav>
      )}
    </div>
  );
}
