import Link from "next/link";
import { Marca } from "@/components/marca";

// Todas as fontes que o site usa, para o princípio "fonte sempre à vista" valer também aqui
const FONTES = [
  { nome: "Câmara dos Deputados", url: "https://dadosabertos.camara.leg.br" },
  { nome: "Senado Federal", url: "https://legis.senado.leg.br/dadosabertos" },
  { nome: "Portal da Transparência", url: "https://portaldatransparencia.gov.br" },
  { nome: "TSE", url: "https://dadosabertos.tse.jus.br" },
  { nome: "DataJud (CNJ)", url: "https://www.cnj.jus.br/sistemas/datajud/" },
  { nome: "TransfereGov", url: "https://www.gov.br/transferegov" },
];

const PLATAFORMA = [
  { nome: "Buscar parlamentar", href: "/busca" },
  { nome: "Rankings", href: "/rankings" },
  { nome: "Vereadores", href: "/vereadores" },
];

const link =
  "inline-flex min-h-8 items-center underline-offset-4 hover:text-civic-faixa-tinta hover:underline";

export function Footer() {
  return (
    <footer className="bg-civic-faixa text-civic-faixa-suave">
      <div className="mx-auto grid max-w-6xl grid-cols-1 gap-10 px-4 py-12 md:grid-cols-[1.4fr_1fr_1fr]">
        <div>
          <Marca clara />
          <p className="mt-3 max-w-xs text-sm leading-relaxed">
            Confira o que fizeram com o seu voto: gastos, presença, votos, emendas e processos, direto das
            fontes oficiais.
          </p>
        </div>

        <div>
          <h2 className="mb-2 font-sans text-sm font-semibold text-civic-faixa-tinta [font-stretch:100%]">
            Fontes de dados
          </h2>
          <ul className="text-sm">
            {FONTES.map((f) => (
              <li key={f.url}>
                <a href={f.url} target="_blank" rel="noopener noreferrer" className={link}>
                  {f.nome}
                </a>
              </li>
            ))}
          </ul>
        </div>

        <div>
          <h2 className="mb-2 font-sans text-sm font-semibold text-civic-faixa-tinta [font-stretch:100%]">
            Plataforma
          </h2>
          <ul className="text-sm">
            {PLATAFORMA.map((p) => (
              <li key={p.href}>
                <Link href={p.href} className={link}>
                  {p.nome}
                </Link>
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div className="border-t border-white/10">
        <div className="mx-auto flex max-w-6xl flex-col justify-between gap-1 px-4 py-4 text-sm sm:flex-row">
          <p>Dados abertos, código aberto, feito para quem vota.</p>
          <p>&copy; {new Date().getFullYear()} Clareza no Voto</p>
        </div>
      </div>
    </footer>
  );
}
