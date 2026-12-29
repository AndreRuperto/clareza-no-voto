"use client";

import { useCallback, useEffect, useId, useState, type ReactNode } from "react";
import { fetchIndicadoresMandato } from "@/lib/api";
import { legislaturaEm, legislaturasComDados, PRIMEIRO_ANO, rotuloMandato } from "@/lib/legislatura";
import { EXPLICACAO_VINCULO } from "@/lib/processos";
import { Estado, estadoPorPercentil } from "@/components/ui/estado";
import { Numero } from "@/components/ui/numero";

/* ---------- tipos da API (/politicos/{id}/indicadores-mandato) ---------- */

type Status = "ok" | "insuficiente" | "indisponivel";

interface Indicador {
  chave: string;
  titulo: string;
  unidade: string;
  status: Status;
  valor: number | null;
  mediana: number | null;
  percentil: number | null;
  n_pares: number;
  /** Colegas do período sem dado suficiente: fora da mediana. */
  n_sem_dado?: number;
  distribuicao: number[];
  detalhe: Record<string, unknown>;
  fonte_url: string;
}

interface Resposta {
  casa: "camara" | "senado";
  periodo: { chave: string; inicio: string; fim: string; legislatura?: number | null };
  indicadores: Indicador[];
}

/* ---------- textos ---------- */

interface OpcaoPeriodo {
  valor: string;
  rotulo: string;
}

/** Grupos de botões: um só enquanto há um mandato com dados; mandatos e anos separados a partir do segundo. */
function periodosDisponiveis(congresso: boolean, hoje = new Date()): OpcaoPeriodo[][] {
  const anos: OpcaoPeriodo[] = [];
  for (let a = hoje.getFullYear(); a >= PRIMEIRO_ANO; a--) {
    anos.push({ valor: `ano:${a}`, rotulo: String(a) });
  }
  const legislaturas = legislaturasComDados(hoje);
  if (!congresso || legislaturas.length < 2) return [[{ valor: "mandato", rotulo: "Mandato" }, ...anos]];
  return [legislaturas.map((n) => ({ valor: `legislatura:${n}`, rotulo: rotuloMandato(n) })), anos];
}

const num = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 1 });
const moeda = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 });

function formatarValor(ind: Indicador): string {
  if (ind.valor === null) return "—";
  if (ind.unidade === "%") return `${num.format(ind.valor)}%`;
  return num.format(ind.valor);
}

function d(ind: Indicador, campo: string): number {
  const v = ind.detalhe[campo];
  return typeof v === "number" ? v : 0;
}

/** Número bruto que formou o indicador, em frase curta. */
function textoBruto(ind: Indicador, nomeCasa: string): string {
  const mediana =
    ind.mediana !== null
      ? ` Mediana ${nomeCasa}: ${ind.unidade === "%" ? `${num.format(ind.mediana)}%` : num.format(ind.mediana)}.`
      : "";
  switch (ind.chave) {
    case "presenca":
      return `Presente em ${d(ind, "presencas")} de ${d(ind, "sessoes")} sessões.${mediana}`;
    case "uso_cota":
      return `Gastou ${moeda.format(d(ind, "gasto"))} de ${moeda.format(d(ind, "teto_periodo"))} disponíveis.${mediana}`;
    case "gastos_atipicos": {
      // Só as despesas fora do padrão: "0" aqui não quer dizer que não houve gasto
      const n = ind.valor ?? 0;
      if (n === 0) return `Nenhuma despesa fora do padrão no período.${mediana}`;
      const rotulo = n === 1 ? "1 despesa fora do padrão" : `${num.format(n)} despesas fora do padrão`;
      return `${rotulo}, somando ${moeda.format(d(ind, "valor_total"))}.${mediana}`;
    }
    case "fidelidade_partido":
    case "alinhamento_governo":
      return `Votou igual à orientação em ${d(ind, "votos_iguais")} de ${d(ind, "votos_comparaveis")} votações.${mediana}`;
    default:
      return mediana.trim();
  }
}

/** Frase de comparação que se entende sem cor. */
function textoComparacao(ind: Indicador, pares: string): string | null {
  if (ind.percentil === null) return null;
  const p = ind.percentil;
  // "mais que 0% dos deputados" não se entende: nas pontas, dizer quem é o menor ou o maior
  if (p === 0 || p === 100) {
    const ponta = p === 0 ? "O menor" : "O maior";
    const oQue: Record<string, string> = {
      presenca: "valor de presença",
      uso_cota: "uso da cota",
      gastos_atipicos: "número de despesas fora do padrão",
      fidelidade_partido: "fidelidade ao partido",
      alinhamento_governo: "alinhamento ao governo",
    };
    return oQue[ind.chave] ? `${ponta} ${oQue[ind.chave]} entre os ${pares}.` : null;
  }
  switch (ind.chave) {
    case "presenca":
      return `Mais presente que ${p}% dos ${pares}.`;
    case "uso_cota":
      return `Usou mais da cota que ${p}% dos ${pares}.`;
    case "gastos_atipicos":
      return `Teve mais despesas fora do padrão que ${p}% dos ${pares}.`;
    case "fidelidade_partido":
      return `Seguiu o próprio partido mais vezes que ${p}% dos ${pares}.`;
    case "alinhamento_governo":
      return `Votou com o governo mais vezes que ${p}% dos ${pares}.`;
    default:
      return null;
  }
}

const COMO_CALCULAMOS: Record<string, string> = {
  presenca:
    "Sessões deliberativas do plenário em que o parlamentar registrou presença, divididas pelo total de sessões do período.",
  uso_cota:
    "Soma das despesas da cota parlamentar no período, dividida pelo valor mensal da cota do estado vezes o número de meses.",
  gastos_atipicos:
    "Despesas entre as 1% de maior valor da mesma categoria, na mesma Casa e no mesmo ano (só categorias com pelo menos 100 despesas). Fora do padrão não quer dizer irregular: são as que vale abrir primeiro.",
  fidelidade_partido:
    "Só votações nominais em que o partido orientou Sim ou Não e o parlamentar votou Sim ou Não. Abstenção, obstrução e ausência ficam fora da conta. O cálculo usa o partido atual. Para quem trocou de partido, o número sai distorcido: os votos dados no partido antigo são comparados com a orientação do partido de hoje.",
  alinhamento_governo:
    "Mesmo cálculo da fidelidade, usando a orientação do líder do governo. Votar com o governo não é bom nem ruim: é uma posição.",
  processos:
    "Processos da base pública do CNJ (DataJud) em que a parte é este parlamentar, confirmado pelo documento. A base não informa condenação de forma confiável, então não comparamos.",
};

function textoDetalhe(ind: Indicador): string[] {
  switch (ind.chave) {
    case "presenca":
      // A Câmara só publica quem esteve presente: chamar a falta de "sem justificativa" seria inventar
      if (typeof ind.detalhe.faltas_nao_justificadas !== "number")
        return [`Faltas: ${d(ind, "sessoes") - d(ind, "presencas")}. A fonte que usamos não informa o motivo.`];
      return [
        `Faltas justificadas: ${d(ind, "faltas_justificadas")}`,
        `Faltas sem justificativa: ${d(ind, "faltas_nao_justificadas")}`,
      ];
    case "fidelidade_partido":
    case "alinhamento_governo":
      return [`Obstruções: ${d(ind, "obstrucoes")}`, `Abstenções: ${d(ind, "abstencoes")}`];
    case "processos": {
      const porPolo = (ind.detalhe.por_polo ?? {}) as Record<string, number>;
      const nomes: Record<string, string> = { passivo: "No polo passivo", ativo: "No polo ativo", nao_informado: "Polo não informado" };
      const linhas = Object.entries(porPolo).map(([polo, n]) => `${nomes[polo] ?? polo}: ${n}`);
      const fora = Number(ind.detalhe.nao_confirmados ?? 0);
      if (fora > 0) linhas.push(`Com o mesmo nome, sem documento para confirmar (fora da conta): ${fora}`);
      return linhas;
    }
    default:
      return [];
  }
}

/* ---------- estado (cor + ícone + palavra) ---------- */

function EstadoIndicador({ ind }: { ind: Indicador }) {
  if (ind.status === "indisponivel")
    // Uso da cota: o gasto existe (está na aba Gastos); o que falta é o limite para comparar
    return ind.chave === "uso_cota" ? (
      <Estado tipo="indisponivel">Sem limite para comparar</Estado>
    ) : (
      <Estado tipo="indisponivel" />
    );
  if (ind.status === "insuficiente") return <Estado tipo="insuficiente" />;
  const n = ind.valor ?? 0;
  switch (ind.chave) {
    case "processos":
      return n > 0 ? (
        <Estado tipo="processos">{n === 1 ? "1 confirmado" : `${num.format(n)} confirmados`}</Estado>
      ) : (
        <Estado tipo="sem-processos" />
      );
    case "gastos_atipicos":
      return n > 0 ? (
        <Estado tipo="fora-padrao">{n === 1 ? "1 despesa fora do padrão" : `${num.format(n)} despesas fora do padrão`}</Estado>
      ) : (
        <Estado tipo="dentro-padrao" />
      );
    case "fidelidade_partido":
      return n >= 50 ? <Estado tipo="segue" /> : <Estado tipo="diverge" />;
  }
  if (ind.percentil === null) return null;
  const posicao = estadoPorPercentil(ind.percentil);
  if (ind.chave === "alinhamento_governo") {
    const rotulo = {
      acima: "Mais com o governo que os colegas",
      faixa: "Na faixa dos colegas",
      abaixo: "Menos com o governo que os colegas",
    }[posicao];
    return <Estado tipo={posicao}>{rotulo}</Estado>;
  }
  return <Estado tipo={posicao} />;
}

/* ---------- régua com os colegas ---------- */

function posicao(v: number, min: number, max: number): number {
  if (max === min) return 500;
  return ((v - min) / (max - min)) * 1000;
}

// Espalhamento vertical determinístico (evita sobreposição total sem depender de Math.random)
function jitter(i: number): number {
  const x = Math.sin((i + 1) * 12.9898) * 43758.5453;
  return x - Math.floor(x);
}

function Regua({ ind, nomeCasa }: { ind: Indicador; nomeCasa: string }) {
  const valores = ind.distribuicao;
  if (ind.valor === null || valores.length === 0) return null;
  const min = 0;
  const max = ind.unidade === "%" ? Math.max(100, ...valores) : Math.max(1, ...valores);
  const xParl = posicao(ind.valor, min, max);
  const xMed = ind.mediana !== null ? posicao(ind.mediana, min, max) : null;
  const unidade = ind.unidade === "%" ? "%" : "";
  const descricao =
    `${ind.titulo}: ${formatarValor(ind)}.` +
    (ind.mediana !== null ? ` Mediana ${nomeCasa}: ${num.format(ind.mediana)}${unidade}.` : "") +
    (ind.percentil === null
      ? ""
      : ind.percentil === 0
        ? ` Nenhum dos ${ind.n_pares} colegas fica abaixo.`
        : ind.percentil === 100
          ? ` Todos os ${ind.n_pares} colegas ficam abaixo.`
          : ` ${ind.percentil}% dos ${ind.n_pares} colegas ficam abaixo.`);

  return (
    <figure className="mt-3">
      {/* Margem lateral de 8px para o ponto do parlamentar não ser cortado nas pontas */}
      <div className="px-2">
        <div role="img" aria-label={descricao} className="relative h-14">
          <div aria-hidden="true" className="absolute inset-x-0 bottom-1 h-0.5 bg-filete" />
          {valores.map((v, i) => (
            <span
              key={i}
              aria-hidden="true"
              className="absolute size-1.5 -translate-x-1/2 rounded-full bg-ind-pares"
              style={{ left: `${posicao(v, min, max) / 10}%`, top: `${4 + jitter(i) * 36}px` }}
            />
          ))}
          {xMed !== null && (
            <span
              aria-hidden="true"
              className="absolute inset-y-0 w-0 -translate-x-1/2 border-l-[1.5px] border-dashed border-tinta"
              style={{ left: `${xMed / 10}%` }}
            />
          )}
          <span
            aria-hidden="true"
            className="absolute top-[14px] size-4 -translate-x-1/2 rounded-full bg-tinta ring-[3px] ring-folha motion-safe:transition-[left] motion-safe:duration-300 motion-safe:ease-out"
            style={{ left: `${xParl / 10}%` }}
          />
        </div>
      </div>
      <figcaption className="mt-1 flex justify-between text-sm text-tinta-2 tabular-nums" aria-hidden="true">
        <span>{num.format(min)}{unidade}</span>
        <span className="inline-flex items-center gap-1.5">
          <svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true">
            <circle cx="7" cy="7" r="5" fill="var(--tinta)" />
          </svg>
          Este parlamentar
          <svg width="10" height="14" viewBox="0 0 10 14" aria-hidden="true" className="ml-2">
            <line x1="5" x2="5" y1="0" y2="14" stroke="var(--tinta)" strokeWidth="1.5" strokeDasharray="3 3" />
          </svg>
          Mediana
        </span>
        <span>{num.format(max)}{unidade}</span>
      </figcaption>
    </figure>
  );
}

/* ---------- linha de um indicador ---------- */

function LinhaIndicador({
  ind,
  nomeCasa,
  pares,
  periodo,
}: {
  ind: Indicador;
  nomeCasa: string;
  pares: string;
  periodo: string;
}) {
  const [aberto, setAberto] = useState(false);
  const idDetalhe = useId();
  const comparacao = textoComparacao(ind, pares);
  const extras = textoDetalhe(ind);

  let corpo: ReactNode;
  if (ind.status === "indisponivel") {
    corpo = (
      <p className="mt-1 text-base text-tinta-2">
        {String(ind.detalhe.motivo ?? "Não há fonte pública para calcular este indicador.")}
      </p>
    );
  } else if (ind.status === "insuficiente") {
    const motivo =
      typeof ind.detalhe.motivo === "string" ? ind.detalhe.motivo : "Poucos registros neste período para comparar.";
    corpo = (
      <p className="mt-1 text-base text-tinta-2">
        {motivo}
        {periodo.startsWith("ano:") && " Escolha o mandato para ver o período todo."}
      </p>
    );
  } else if (ind.chave === "processos") {
    corpo = (
      <p className="mt-2 text-base text-tinta-2">
        {ind.valor
          ? "Processos em que a fonte confirma, pelo documento, que a parte é este parlamentar. Ter processo não significa condenação."
          : `Nenhum processo com identidade confirmada. ${EXPLICACAO_VINCULO}`}
      </p>
    );
  } else {
    corpo = (
      <>
        <Regua ind={ind} nomeCasa={nomeCasa} />
        <p className="mt-2 text-base text-tinta tabular-nums">{textoBruto(ind, nomeCasa)}</p>
        {comparacao && <p className="text-base font-semibold text-tinta">{comparacao}</p>}
      </>
    );
  }

  return (
    <li
      className={
        "py-5 border-b border-filete last:border-b-0" +
        (ind.status === "indisponivel" ? " -mx-4 px-4 sm:-mx-6 sm:px-6 bg-hachura" : "")
      }
    >
      <div className="flex items-baseline justify-between gap-4">
        <h3 className="font-sans text-base font-semibold text-tinta" style={{ fontStretch: "100%" }}>
          {ind.titulo}
        </h3>
        {ind.status === "ok" && ind.chave !== "processos" && (
          <span className="num text-[28px] font-semibold leading-none tracking-tight text-tinta">
            <Numero>{formatarValor(ind)}</Numero>
          </span>
        )}
      </div>
      <div className="mt-2">
        <EstadoIndicador ind={ind} />
      </div>
      {corpo}
      <button
        type="button"
        aria-expanded={aberto}
        aria-controls={idDetalhe}
        onClick={() => setAberto((a) => !a)}
        className="mt-2 -ml-2 inline-flex min-h-11 items-center gap-1 rounded px-2 text-[15px] font-semibold text-azul-doc underline underline-offset-4 hover:decoration-2"
      >
        {aberto ? "Esconder detalhes" : "Ver de onde vem"}
      </button>
      {aberto && (
        <div id={idDetalhe} className="mt-1 max-w-prose space-y-2 text-base text-tinta-2">
          {extras.length > 0 && (
            <ul className="text-tinta tabular-nums">
              {extras.map((t) => (
                <li key={t}>{t}</li>
              ))}
            </ul>
          )}
          <p>{COMO_CALCULAMOS[ind.chave]}</p>
          {ind.mediana !== null && ind.n_sem_dado !== undefined && (
            <p>
              A mediana usa {num.format(ind.n_pares)} parlamentares com dado suficiente no período.{" "}
              {ind.n_sem_dado === 0
                ? "Ninguém ficou de fora."
                : `${num.format(ind.n_sem_dado)} ${ind.n_sem_dado === 1 ? "ficou" : "ficaram"} de fora: sem dado não conta como zero.`}
            </p>
          )}
          <p>
            Fonte:{" "}
            <a
              href={ind.fonte_url}
              target="_blank"
              rel="noopener noreferrer"
              className="text-azul-doc underline underline-offset-4"
            >
              {new URL(ind.fonte_url).hostname}
            </a>
          </p>
        </div>
      )}
    </li>
  );
}

/* ---------- módulo ---------- */

function lerPeriodoDaUrl(): string {
  if (typeof window === "undefined") return "mandato";
  const p = new URLSearchParams(window.location.search).get("periodo");
  return p && (p === "mandato" || /^(ano:\d{4}|legislatura:\d{2})$/.test(p)) ? p : "mandato";
}

function formatarData(iso: string): string {
  const [a, m, dia] = iso.split("-");
  return `${dia}/${m}/${a}`;
}

export function IndicadoresMandato({ politicoId, congresso = true }: { politicoId: number; congresso?: boolean }) {
  // Monta só no cliente (o perfil carrega o político via fetch antes), então ler a URL aqui é seguro
  const [periodo, setPeriodo] = useState(lerPeriodoDaUrl);
  const [tentativa, setTentativa] = useState(0);
  const pedido = `${politicoId}|${periodo}|${tentativa}`;
  // Último resultado recebido, marcado com o pedido que o gerou; "carregando" é derivado disso
  const [resultado, setResultado] = useState<{ pedido: string; dados?: Resposta; erro?: true } | null>(null);
  const [dados, setDados] = useState<Resposta | null>(null);
  const grupos = periodosDisponiveis(congresso);
  const temMandatos = grupos.length > 1;
  // "mandato" é resolvido pela API: marca o botão da legislatura que ela usou
  const legislaturaUsada = dados?.periodo.chave === "mandato" ? dados.periodo.legislatura : null;
  const escolhido = temMandatos && periodo === "mandato" && legislaturaUsada ? `legislatura:${legislaturaUsada}` : periodo;
  const usaMandatoAnterior =
    periodo === "mandato" && !!legislaturaUsada && legislaturaUsada < legislaturaEm(new Date());

  useEffect(() => {
    let vivo = true;
    fetchIndicadoresMandato(politicoId, periodo)
      .then((r: Resposta) => {
        if (!vivo) return;
        setDados(r);
        setResultado({ pedido, dados: r });
      })
      .catch(() => vivo && setResultado({ pedido, erro: true }));
    return () => {
      vivo = false;
    };
  }, [politicoId, periodo, pedido]);

  const carregando = resultado?.pedido !== pedido;
  const erro = !carregando && resultado?.erro === true;
  const carregar = useCallback(() => setTentativa((t) => t + 1), []);

  function escolherPeriodo(valor: string) {
    setPeriodo(valor);
    const url = new URL(window.location.href);
    url.searchParams.set("periodo", valor);
    window.history.replaceState(null, "", url);
  }

  const senado = dados?.casa === "senado";
  const nomeCasa = senado ? "do Senado" : "da Câmara";
  const pares = senado ? "senadores" : "deputados";

  return (
    <section
      aria-labelledby="indicadores-titulo"
      className="mt-8 rounded-xl border border-filete bg-folha px-4 sm:px-6"
    >
      <div className="flex flex-col gap-3 pt-5 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h2 id="indicadores-titulo" className="text-xl font-bold text-tinta">
            Como se compara aos colegas
          </h2>
          <p className="mt-1 text-base text-tinta-2">
            {dados
              ? `De ${formatarData(dados.periodo.inicio)} a ${formatarData(dados.periodo.fim)}, com dados oficiais.`
              : "Dados oficiais da Câmara, do Senado e do CNJ."}
          </p>
          {usaMandatoAnterior && (
            <p className="mt-1 text-base text-tinta-2">
              É o mandato mais recente com sessões suficientes para comparar.
            </p>
          )}
        </div>
        <div role="group" aria-label="Período" className="flex w-full flex-col gap-2 sm:w-auto sm:items-end">
          {grupos.map((periodos) => (
            <div key={periodos[0].valor} className="flex w-full rounded border border-filete sm:w-auto">
              {periodos.map((p) => {
                const ativo = p.valor === escolhido;
                return (
                  <button
                    key={p.valor}
                    type="button"
                    aria-pressed={ativo}
                    onClick={() => escolherPeriodo(p.valor)}
                    className={
                      "min-h-11 min-w-11 flex-auto px-1.5 text-[15px] tabular-nums sm:flex-none sm:px-3 sm:text-base first:rounded-l last:rounded-r focus-visible:relative " +
                      (ativo
                        ? "bg-tinta font-semibold text-folha"
                        : "text-tinta hover:bg-papel")
                    }
                  >
                    {p.rotulo}
                  </button>
                );
              })}
            </div>
          ))}
        </div>
      </div>

      {erro ? (
        <div className="py-8">
          <p className="text-base text-tinta">
            Não foi possível carregar os indicadores agora. Pode ser instabilidade momentânea do servidor.
          </p>
          <button
            type="button"
            onClick={carregar}
            className="mt-3 min-h-11 rounded border border-tinta px-4 text-base font-semibold text-tinta"
          >
            Tentar de novo
          </button>
        </div>
      ) : !dados && carregando ? (
        <ul aria-busy="true" aria-label="Carregando indicadores">
          {[0, 1, 2].map((i) => (
            <li key={i} className="py-5 border-b border-filete last:border-b-0">
              <div className="skeleton h-5 w-48" />
              <div className="skeleton mt-4 h-12 w-full" />
            </li>
          ))}
        </ul>
      ) : dados ? (
        <ul aria-busy={carregando} className={carregando ? "opacity-60" : undefined}>
          {dados.indicadores.map((ind) => (
            <LinhaIndicador key={ind.chave} ind={ind} nomeCasa={nomeCasa} pares={pares} periodo={dados.periodo.chave} />
          ))}
        </ul>
      ) : null}
    </section>
  );
}
