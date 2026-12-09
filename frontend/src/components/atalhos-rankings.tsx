import Link from "next/link";
import { Banknote, Calendar, ChevronRight, GitFork, Landmark, Receipt, Scale, type LucideIcon } from "lucide-react";

const ATALHOS: { aba: string; titulo: string; descricao: string; Icone: LucideIcon }[] = [
  { aba: "gastos", titulo: "Gastos da cota", descricao: "Quem mais usou dinheiro do gabinete", Icone: Receipt },
  { aba: "presenca", titulo: "Presença", descricao: "Sessões do plenário em que esteve", Icone: Calendar },
  { aba: "fidelidade", titulo: "Fidelidade ao partido", descricao: "Quanto vota igual à orientação", Icone: GitFork },
  { aba: "emendas", titulo: "Emendas", descricao: "Planos de emendas Pix desde 2023", Icone: Landmark },
  { aba: "processos", titulo: "Processos", descricao: "Encontrados no DataJud pelo nome", Icone: Scale },
  { aba: "financiamento", titulo: "Campanha", descricao: "Receita declarada ao TSE", Icone: Banknote },
];

// "Comece por um ranking" (prancha "1 · Início"): cada linha abre /rankings já na aba certa
export function AtalhosRankings() {
  return (
    <section aria-labelledby="atalhos-titulo" className="mx-auto max-w-5xl px-4 pt-10">
      <h2 id="atalhos-titulo" className="text-2xl font-extrabold tracking-tight text-tinta">
        Comece por um ranking
      </h2>
      <ul className="mt-3 grid overflow-hidden rounded-xl border border-filete bg-folha sm:grid-cols-2">
        {ATALHOS.map(({ aba, titulo, descricao, Icone }, i) => (
          <li
            key={aba}
            className={`border-filete ${i > 0 ? "border-t" : ""} ${i === 1 ? "sm:border-t-0" : ""} ${i % 2 === 1 ? "sm:border-l" : ""}`}
          >
            <Link
              href={aba === "gastos" ? "/rankings" : `/rankings?aba=${aba}`}
              className="flex min-h-[64px] items-center gap-3 px-4 py-3 hover:bg-papel"
            >
              <Icone aria-hidden className="size-[22px] shrink-0 text-tinta" strokeWidth={1.75} />
              <span className="flex min-w-0 flex-1 flex-col">
                <span className="text-[15px] font-semibold text-tinta">{titulo}</span>
                <span className="text-[13px] text-tinta-2">{descricao}</span>
              </span>
              <ChevronRight aria-hidden className="size-[18px] shrink-0 text-tinta-2" />
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
