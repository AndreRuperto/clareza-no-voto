export function Footer() {
  return (
    <footer className="py-8 px-4 bg-gray-900 text-gray-400 text-center">
      <p className="mb-2">
        Clareza no Voto — Transparência política para todos
      </p>
      <p className="text-sm">
        Dados de{" "}
        <a
          href="https://dadosabertos.camara.leg.br"
          className="underline hover:text-white"
          target="_blank"
          rel="noopener noreferrer"
        >
          Câmara
        </a>
        ,{" "}
        <a
          href="https://legis.senado.leg.br/dadosabertos"
          className="underline hover:text-white"
          target="_blank"
          rel="noopener noreferrer"
        >
          Senado
        </a>{" "}
        e{" "}
        <a
          href="https://portaldatransparencia.gov.br"
          className="underline hover:text-white"
          target="_blank"
          rel="noopener noreferrer"
        >
          Portal da Transparência
        </a>
        .
      </p>
    </footer>
  );
}
