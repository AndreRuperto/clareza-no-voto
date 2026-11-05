"use client";

import { useSyncExternalStore } from "react";
import { Moon, Sun } from "lucide-react";

/**
 * Tema claro/escuro. Sem escolha salva, segue o sistema. O script em layout.tsx
 * aplica a classe .dark antes da primeira pintura; aqui só lemos e trocamos.
 */
const CHAVE = "tema";

function assinar(aviso: () => void) {
  const obs = new MutationObserver(aviso);
  obs.observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
  const mq = window.matchMedia("(prefers-color-scheme: dark)");
  const aoMudarSistema = () => {
    let salvo: string | null = null;
    try {
      salvo = localStorage.getItem(CHAVE);
    } catch {}
    if (!salvo) document.documentElement.classList.toggle("dark", mq.matches);
  };
  mq.addEventListener("change", aoMudarSistema);
  return () => {
    obs.disconnect();
    mq.removeEventListener("change", aoMudarSistema);
  };
}

const lerEscuro = () => document.documentElement.classList.contains("dark");

export function ThemeToggle({ className = "" }: { className?: string }) {
  const escuro = useSyncExternalStore(assinar, lerEscuro, () => false);

  function alternar() {
    const proximo = !escuro;
    document.documentElement.classList.toggle("dark", proximo);
    try {
      localStorage.setItem(CHAVE, proximo ? "escuro" : "claro");
    } catch {}
  }

  const rotulo = escuro ? "Usar tema claro" : "Usar tema escuro";
  return (
    <button
      type="button"
      onClick={alternar}
      aria-label={rotulo}
      title={rotulo}
      className={`inline-flex items-center justify-center size-11 rounded-md text-muted-foreground hover:text-foreground hover:bg-muted focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring transition-colors ${className}`}
    >
      {escuro ? <Sun className="size-5" aria-hidden /> : <Moon className="size-5" aria-hidden />}
    </button>
  );
}

/** Roda no <head>, antes da pintura, para não piscar o tema errado. */
export const SCRIPT_TEMA = `(function(){try{var t=localStorage.getItem("${CHAVE}");var e=t?t==="escuro":window.matchMedia("(prefers-color-scheme: dark)").matches;if(e)document.documentElement.classList.add("dark")}catch(_){}})();`;
