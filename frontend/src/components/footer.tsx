import Image from "next/image";
import Link from "next/link";

export function Footer() {
  return (
    <footer className="bg-civic-blue text-blue-200">
      <div className="max-w-6xl mx-auto px-4 py-12">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-10">
          {/* Brand */}
          <div>
            <div className="flex items-center gap-2 mb-3">
              <Image
                src="/logo-icon-new.png"
                alt="Clareza no Voto"
                width={32}
                height={32}
                className="rounded-md"
              />
              <span className="text-lg font-bold text-white">
                Clareza no Voto
              </span>
            </div>
            <p className="text-sm text-blue-300/70 leading-relaxed max-w-xs">
              Transparencia politica para todos. Acompanhe seus representantes
              com dados oficiais atualizados.
            </p>
          </div>

          {/* Data sources */}
          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-blue-300/50 mb-4">
              Fontes de dados
            </h3>
            <ul className="space-y-2 text-sm">
              <li>
                <a
                  href="https://dadosabertos.camara.leg.br"
                  className="hover:text-white transition-colors"
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  Camara dos Deputados
                </a>
              </li>
              <li>
                <a
                  href="https://legis.senado.leg.br/dadosabertos"
                  className="hover:text-white transition-colors"
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  Senado Federal
                </a>
              </li>
              <li>
                <a
                  href="https://portaldatransparencia.gov.br"
                  className="hover:text-white transition-colors"
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  Portal da Transparencia
                </a>
              </li>
            </ul>
          </div>

          {/* Platform links */}
          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-blue-300/50 mb-4">
              Plataforma
            </h3>
            <ul className="space-y-2 text-sm">
              <li>
                <Link
                  href="/dashboard"
                  className="hover:text-white transition-colors"
                >
                  Dashboard
                </Link>
              </li>
              <li>
                <Link
                  href="/feed"
                  className="hover:text-white transition-colors"
                >
                  Feed
                </Link>
              </li>
              <li>
                <Link
                  href="/busca"
                  className="hover:text-white transition-colors"
                >
                  Buscar
                </Link>
              </li>
            </ul>
          </div>
        </div>
      </div>

      {/* Bottom bar */}
      <div className="border-t border-blue-300/10">
        <div className="max-w-6xl mx-auto px-4 py-4 flex flex-col sm:flex-row items-center justify-between gap-2 text-xs text-blue-300/50">
          <p>Dados abertos &middot; Codigo aberto &middot; Feito para o cidadao</p>
          <p>&copy; {new Date().getFullYear()} Clareza no Voto</p>
        </div>
      </div>
    </footer>
  );
}
