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
import { fetchPolitico } from "@/lib/api";
import { ArrowLeft, UserX } from "lucide-react";
import { AvisoPagina, BOTAO_PRIMARIO } from "@/components/aviso-pagina";

interface Politico {
  id: number;
  nome: string;
  partido: string | null;
  estado: string | null;
  municipio: string | null;
  cargo_atual: string;
  foto_url: string | null;
}

export default function PoliticoPage() {
  const params = useParams();
  const id = Number(params.id);
  const [politico, setPolitico] = useState<Politico | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (id) {
      fetchPolitico(id)
        .then(setPolitico)
        .catch(() => setError("Político não encontrado"));
    }
  }, [id]);

  if (error) {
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

        {!isVereador && <IndicadoresMandato politicoId={id} />}

        <DetalhesPolitico politicoId={id} vereador={isVereador} nome={politico.nome} />
      </div>
      <Footer />
    </>
  );
}
