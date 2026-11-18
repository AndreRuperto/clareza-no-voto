import Link from "next/link";
import { type LucideIcon } from "lucide-react";

export const BOTAO_PRIMARIO =
  "inline-flex min-h-11 items-center justify-center gap-2 rounded-lg bg-tinta px-5 text-sm font-semibold text-folha hover:bg-tinta/90";
export const BOTAO_SECUNDARIO =
  "inline-flex min-h-11 items-center justify-center gap-2 rounded-lg border-[1.5px] border-tinta bg-folha px-5 text-sm font-semibold text-tinta hover:bg-grafite-claro";

const ATALHOS = [
  { href: "/busca", titulo: "Buscar um parlamentar", texto: "Pelo nome, partido ou estado" },
  { href: "/rankings", titulo: "Rankings", texto: "Gastos, presença e votos comparados" },
  { href: "/vereadores", titulo: "Vereadores", texto: "Câmaras municipais, cidade a cidade" },
];

/** Miolo das páginas de erro e de endereço inexistente: ícone, título, texto, ações e atalhos. */
export function AvisoPagina({
  Icone,
  sobretitulo,
  titulo,
  texto,
  acoes,
  rodape,
}: {
  Icone: LucideIcon;
  sobretitulo: string;
  titulo: string;
  texto: string;
  acoes: React.ReactNode;
  rodape?: React.ReactNode;
}) {
  return (
    <main className="mx-auto w-full max-w-2xl flex-1 px-4 pb-16 pt-12">
      <span aria-hidden className="flex size-12 items-center justify-center rounded-xl bg-grafite-claro text-tinta">
        <Icone className="size-6" strokeWidth={1.75} />
      </span>
      <p className="num mt-6 text-sm font-semibold uppercase tracking-wide text-tinta-2">{sobretitulo}</p>
      <h1 className="mt-1 text-[32px] font-extrabold leading-tight tracking-tight text-tinta">{titulo}</h1>
      <p className="mt-3 max-w-prose text-base text-tinta-2">{texto}</p>
      <div className="mt-6 flex flex-wrap gap-3">{acoes}</div>

      <nav aria-label="Outros caminhos" className="mt-10">
        <h2 className="mb-3 font-sans text-sm font-semibold text-tinta [font-stretch:100%]">Ou comece por aqui</h2>
        <ul className="overflow-hidden rounded-xl border border-filete bg-folha">
          {ATALHOS.map(({ href, titulo: t, texto: d }) => (
            <li key={href} className="border-b border-grafite-claro last:border-b-0">
              <Link href={href} className="flex min-h-14 flex-col justify-center px-4 py-3 hover:bg-papel">
                <span className="text-[15px] font-semibold text-tinta">{t}</span>
                <span className="text-[13px] text-tinta-2">{d}</span>
              </Link>
            </li>
          ))}
        </ul>
      </nav>
      {rodape}
    </main>
  );
}
