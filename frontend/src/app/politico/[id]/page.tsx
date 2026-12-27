"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { PerfilHeader } from "@/components/perfil-header";
import { IndicadoresMandato } from "@/components/indicadores-mandato";
import { DetalhesPolitico } from "@/components/detalhes-politico";
import { Navbar } from "@/components/navbar";
import { Footer } from "@/components/footer";
import { SkeletonProfile } from "@/components/skeleton";
import { ErroApi, fetchPolitico } from "@/lib/api";
import { ArrowLeft, CloudOff, RotateCw, UserX } from "lucide-react";
import { AvisoPagina, BOTAO_PRIMARIO, BOTAO_SECUNDARIO } from "@/components/aviso-pagina";

interface Politico {
  id: number;
  nome: string;
  partido: string | null;
  estado: string | null;
  municipio: string | null;
  cargo_atual: string;
  foto_url: string | null;
}

// Só a Câmara e o Senado têm legislatura; os outros cargos usam as datas do próprio mandato
const CONGRESSO = new Set(["deputado", "ex-deputado", "senador", "ex-senador"]);

export default function PoliticoPage() {
  const params = useParams();
  const id = Number(params.id);
  const [politico, setPolitico] = useState<Politico | null>(null);
  const [tentativa, setTentativa] = useState(0);
  // Só o 404 (ou um endereço sem número) quer dizer que a ficha não existe. O resto é falha de consulta.
  const pedido = `${id}:${tentativa}`;
  const [falha, setFalha] = useState<{ pedido: string; inexistente: boolean } | null>(null);
  const erro = falha?.pedido === pedido ? falha : null;

  useEffect(() => {
    if (!id) return;
    let ativo = true;
    fetchPolitico(id)
      .then((p: Politico) => { if (ativo) setPolitico(p); })
      .catch((e: unknown) => {
        if (ativo) setFalha({ pedido, inexistente: e instanceof ErroApi && e.status === 404 });
      });
    return () => { ativo = false; };
  }, [id, pedido]);

  if (erro && !erro.inexistente) {
    return (
      <div className="flex min-h-screen flex-col bg-papel">
        <Navbar />
        <AvisoPagina
          Icone={CloudOff}
          sobretitulo="Falha na consulta"
          titulo="Não foi possível abrir esta ficha agora"
          texto="A consulta aos nossos dados falhou. Isso não quer dizer que o parlamentar não esteja na base. Tente de novo em instantes."
          acoes={
            <>
              <button type="button" onClick={() => setTentativa((t) => t + 1)} className={BOTAO_PRIMARIO}>
                <RotateCw aria-hidden className="size-4" />
                Tentar novamente
              </button>
              <Link href="/busca" className={BOTAO_SECUNDARIO}>
                Ir para a busca
              </Link>
            </>
          }
        />
        <Footer />
      </div>
    );
  }

  if (erro || !id) {
    return (
      <div className="flex min-h-screen flex-col bg-papel">
        <Navbar />
        <AvisoPagina
          Icone={UserX}
          sobretitulo="Ficha não encontrada"
          titulo="Não achamos este parlamentar"
          texto="O endereço pode estar errado ou o mandato pode ter saído da nossa base. Procure pelo nome na busca."
          acoes={
            <Link href="/busca" className={BOTAO_PRIMARIO}>
              <ArrowLeft aria-hidden className="size-4" />
              Voltar para a busca
            </Link>
          }
        />
        <Footer />
      </div>
    );
  }

  if (!politico) {
    return (
      <>
        <Navbar />
        <div className="max-w-5xl mx-auto py-8 px-4">
          <SkeletonProfile />
        </div>
      </>
    );
  }

  const isVereador = politico.cargo_atual === "vereador";

  return (
    <>
      <Navbar />
      <div className="max-w-5xl mx-auto py-8 px-4">
        <PerfilHeader politico={politico} />

        {!isVereador && <IndicadoresMandato politicoId={id} congresso={CONGRESSO.has(politico.cargo_atual)} />}

        <DetalhesPolitico politicoId={id} vereador={isVereador} nome={politico.nome} />
      </div>
      <Footer />
    </>
  );
}
