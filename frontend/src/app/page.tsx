import { Navbar } from "@/components/navbar";
import { Hero } from "@/components/hero";
import { AtalhosRankings } from "@/components/atalhos-rankings";
import { Destaques } from "@/components/destaques";
import { Footer } from "@/components/footer";

// Home da prancha "1 · Início": busca, atalhos para cada ranking e números para abrir e conferir
export default function Home() {
  return (
    <>
      <Navbar />
      <main>
        <Hero />
        <AtalhosRankings />
        <Destaques />
      </main>
      <Footer />
    </>
  );
}
