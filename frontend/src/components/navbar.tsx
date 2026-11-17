"use client";

import Link from "next/link";
import { useRouter, usePathname } from "next/navigation";
import { useState } from "react";
import { Menu, Search, BarChart3, Bell, Settings, LogOut, MapPin, LogIn } from "lucide-react";
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from "@/components/ui/sheet";
import { useAuth } from "@/lib/auth";
import { ThemeToggle } from "@/components/theme-toggle";
import { Marca } from "@/components/marca";

const NAV_LINKS = [
  { href: "/busca", label: "Buscar", icon: Search, auth: false },
  { href: "/dashboard", label: "Rankings", icon: BarChart3, auth: true },
  { href: "/vereadores", label: "Vereadores", icon: MapPin, auth: false },
  { href: "/feed", label: "Acompanhando", icon: Bell, auth: true },
  { href: "/admin", label: "Admin", icon: Settings, auth: true },
];

// Cabeçalho da prancha: folha branca, marca à esquerda, links de texto.
// Um só botão primário por tela: aqui não há botão; entrar é um link discreto,
// porque o site é útil sem conta.
export function Navbar() {
  const { isAuthenticated, logout } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  const [open, setOpen] = useState(false);

  function handleLogout() {
    logout();
    router.push("/");
  }

  const visibleLinks = NAV_LINKS.filter((link) => !link.auth || isAuthenticated);
  const ativo = (href: string) => pathname === href || pathname.startsWith(`${href}/`);

  const linkTopo =
    "relative inline-flex min-h-11 items-center px-3 text-[15px] transition-colors duration-[var(--dur-rapido)]";
  const linkMenu =
    "flex min-h-12 items-center gap-3 rounded-lg px-3 text-[15px] font-semibold transition-colors duration-[var(--dur-rapido)]";

  return (
    <nav aria-label="Principal" className="sticky top-0 z-50 border-b border-filete bg-folha">
      <div className="mx-auto flex h-[60px] max-w-6xl items-center justify-between pl-4 pr-2 md:pr-4">
        <Link href="/" aria-label="Clareza no Voto, página inicial" className="rounded-md">
          <Marca />
        </Link>

        {/* Desktop */}
        <div className="hidden items-center gap-1 md:flex">
          {visibleLinks.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              aria-current={ativo(link.href) ? "page" : undefined}
              className={`${linkTopo} ${
                ativo(link.href) ? "font-bold text-tinta" : "font-medium text-tinta-2 hover:text-tinta"
              }`}
            >
              {link.label}
              {ativo(link.href) && (
                <span aria-hidden className="absolute inset-x-3 bottom-0 h-[3px] rounded-t bg-tinta" />
              )}
            </Link>
          ))}

          <div aria-hidden className="mx-2 h-6 w-px bg-filete" />
          <ThemeToggle />

          {isAuthenticated ? (
            <button
              type="button"
              onClick={handleLogout}
              className={`${linkTopo} gap-1.5 font-medium text-tinta-2 hover:text-tinta`}
            >
              <LogOut aria-hidden className="size-4" />
              Sair
            </button>
          ) : (
            <Link href="/login" className={`${linkTopo} font-semibold text-tinta hover:underline underline-offset-4`}>
              Entrar
            </Link>
          )}
        </div>

        {/* Celular */}
        <div className="flex items-center md:hidden">
          <ThemeToggle />
          <Sheet open={open} onOpenChange={setOpen}>
            <SheetTrigger
              render={
                <button
                  type="button"
                  className="flex size-11 items-center justify-center rounded-lg text-tinta"
                />
              }
            >
              <Menu aria-hidden className="size-[22px]" />
              <span className="sr-only">Abrir menu</span>
            </SheetTrigger>
            <SheetContent side="right" className="w-72 bg-folha">
              <SheetHeader>
                <SheetTitle className="font-display text-xl font-extrabold text-tinta [font-stretch:87.5%]">
                  Menu
                </SheetTitle>
              </SheetHeader>
              <div className="mt-2 flex flex-col gap-1 px-2">
                {visibleLinks.map((link) => (
                  <Link
                    key={link.href}
                    href={link.href}
                    aria-current={ativo(link.href) ? "page" : undefined}
                    className={`${linkMenu} ${
                      ativo(link.href) ? "bg-grafite-claro text-tinta" : "text-tinta hover:bg-grafite-claro"
                    }`}
                    onClick={() => setOpen(false)}
                  >
                    <link.icon aria-hidden className="size-5" strokeWidth={1.75} />
                    {link.label}
                  </Link>
                ))}

                <div aria-hidden className="my-3 h-px bg-filete" />

                {isAuthenticated ? (
                  <button
                    type="button"
                    onClick={() => {
                      handleLogout();
                      setOpen(false);
                    }}
                    className={`${linkMenu} text-tinta hover:bg-grafite-claro`}
                  >
                    <LogOut aria-hidden className="size-5" strokeWidth={1.75} />
                    Sair
                  </button>
                ) : (
                  <>
                    <Link
                      href="/login"
                      className={`${linkMenu} text-tinta hover:bg-grafite-claro`}
                      onClick={() => setOpen(false)}
                    >
                      <LogIn aria-hidden className="size-5" strokeWidth={1.75} />
                      Entrar
                    </Link>
                    <Link
                      href="/register"
                      className="px-3 py-2 text-sm text-tinta-2 underline underline-offset-4"
                      onClick={() => setOpen(false)}
                    >
                      Não tem conta? Criar conta
                    </Link>
                  </>
                )}
              </div>
            </SheetContent>
          </Sheet>
        </div>
      </div>
    </nav>
  );
}
