import { Navbar } from "@/components/navbar";
import { Hero } from "@/components/hero";
import { Destaques } from "@/components/destaques";
import { ComoFunciona } from "@/components/como-funciona";
import { PreviewPerfil } from "@/components/preview-perfil";
import { Footer } from "@/components/footer";

export default function Home() {
  return (
    <>
    <Navbar />
    <main>
      <Hero />
      <Destaques />
      <ComoFunciona />
      <PreviewPerfil />
    </main>
    <Footer />
    </>
  );
}
