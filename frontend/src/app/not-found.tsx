import type { Metadata } from "next";
import Link from "next/link";
import { MapPinOff } from "lucide-react";
import { Navbar } from "@/components/navbar";
import { Footer } from "@/components/footer";
import { AvisoPagina, BOTAO_PRIMARIO } from "@/components/aviso-pagina";

export const metadata: Metadata = {
  title: "Página não encontrada — Clareza no Voto",
};

export default function NaoEncontrada() {
  return (
    <div className="flex min-h-screen flex-col bg-papel">
      <Navbar />
      <AvisoPagina
        Icone={MapPinOff}
        sobretitulo="Erro 404"
        titulo="Não achamos esta página"
        texto="O endereço pode ter mudado ou estar digitado errado. Se você veio de um link salvo, procure o parlamentar pela busca."
        acoes={<Link href="/" className={BOTAO_PRIMARIO}>Ir para o início</Link>}
      />
      <Footer />
    </div>
  );
}
