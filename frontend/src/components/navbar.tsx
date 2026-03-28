"use client";

import Image from "next/image";
import Link from "next/link";
import { useRouter, usePathname } from "next/navigation";
import { useState } from "react";
import { Menu, Search, BarChart3, Bell, Settings, LogOut, MapPin } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from "@/components/ui/sheet";
import { useAuth } from "@/lib/auth";

const NAV_LINKS = [
  { href: "/busca", label: "Buscar", icon: Search, auth: false },
  { href: "/vereadores", label: "Vereadores", icon: MapPin, auth: false },
  { href: "/dashboard", label: "Dashboard", icon: BarChart3, auth: true },
  { href: "/feed", label: "Feed", icon: Bell, auth: true },
  { href: "/admin", label: "Admin", icon: Settings, auth: true },
];

export function Navbar() {
  const { isAuthenticated, logout } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  const [open, setOpen] = useState(false);

  function handleLogout() {
    logout();
    router.push("/");
  }

  const visibleLinks = NAV_LINKS.filter(
    (link) => !link.auth || isAuthenticated
  );

  return (
    <nav className="bg-white/95 backdrop-blur-sm border-b border-civic-warm-100 sticky top-0 z-50">
      <div className="max-w-6xl mx-auto px-4 h-16 flex items-center justify-between">
        {/* Logo */}
        <Link href="/" className="flex items-center gap-2 group">
          <Image
            src="/logo-icon-new.png"
            alt="Clareza no Voto"
            width={36}
            height={36}
            className="rounded-md transition-transform group-hover:scale-105"
          />
          <span className="text-xl font-bold text-civic-blue tracking-tight">
            Clareza no Voto
          </span>
        </Link>

        {/* Desktop navigation */}
        <div className="hidden md:flex items-center gap-1">
          {visibleLinks.map((link) => {
            const isActive = pathname === link.href;
            return (
              <Link
                key={link.href}
                href={link.href}
                className={`
                  relative flex items-center gap-1.5 px-3 py-2 text-sm font-medium rounded-md
                  transition-colors duration-150
                  ${
                    isActive
                      ? "text-civic-blue"
                      : "text-muted-foreground hover:text-civic-blue hover:bg-civic-blue-muted/50"
                  }
                `}
              >
                <link.icon className="w-4 h-4" />
                {link.label}
                {isActive && (
                  <span className="absolute bottom-0 left-3 right-3 h-0.5 bg-civic-amber rounded-full" />
                )}
              </Link>
            );
          })}

          <div className="w-px h-6 bg-civic-warm-100 mx-2" />

          {isAuthenticated ? (
            <Button
              variant="outline"
              size="sm"
              onClick={handleLogout}
              className="text-muted-foreground hover:text-civic-red hover:border-civic-red/30"
            >
              <LogOut className="w-4 h-4 mr-1.5" />
              Sair
            </Button>
          ) : (
            <div className="flex items-center gap-2">
              <Link href="/login">
                <Button
                  variant="outline"
                  size="sm"
                  className="border-civic-blue/20 text-civic-blue hover:bg-civic-blue-muted/50"
                >
                  Entrar
                </Button>
              </Link>
              <Link href="/register">
                <Button
                  size="sm"
                  className="bg-civic-amber hover:bg-civic-amber/90 text-white"
                >
                  Cadastrar
                </Button>
              </Link>
            </div>
          )}
        </div>

        {/* Mobile menu */}
        <div className="md:hidden">
          <Sheet open={open} onOpenChange={setOpen}>
            <SheetTrigger
              render={
                <Button variant="ghost" size="icon-sm" />
              }
            >
              <Menu className="w-5 h-5" />
              <span className="sr-only">Menu</span>
            </SheetTrigger>
            <SheetContent side="right" className="w-72">
              <SheetHeader>
                <SheetTitle className="flex items-center gap-2">
                  <span className="w-1 h-5 bg-civic-amber rounded-full" />
                  <span className="text-civic-blue">Menu</span>
                </SheetTitle>
              </SheetHeader>
              <div className="flex flex-col gap-1 px-2 mt-4">
                {visibleLinks.map((link) => {
                  const isActive = pathname === link.href;
                  return (
                    <Link
                      key={link.href}
                      href={link.href}
                      className={`
                        flex items-center gap-3 px-3 py-2.5 rounded-md text-sm font-medium
                        transition-colors duration-150
                        ${
                          isActive
                            ? "bg-civic-blue-muted text-civic-blue"
                            : "text-muted-foreground hover:text-civic-blue hover:bg-civic-blue-muted/50"
                        }
                      `}
                      onClick={() => setOpen(false)}
                    >
                      <link.icon className="w-4 h-4" />
                      {link.label}
                    </Link>
                  );
                })}

                <div className="h-px bg-civic-warm-100 my-3" />

                {isAuthenticated ? (
                  <button
                    onClick={() => {
                      handleLogout();
                      setOpen(false);
                    }}
                    className="flex items-center gap-3 px-3 py-2.5 rounded-md text-sm font-medium text-civic-red hover:bg-civic-red-light transition-colors"
                  >
                    <LogOut className="w-4 h-4" />
                    Sair
                  </button>
                ) : (
                  <>
                    <Link
                      href="/login"
                      className="flex items-center justify-center px-3 py-2.5 rounded-md text-sm font-medium border border-civic-blue/20 text-civic-blue hover:bg-civic-blue-muted/50 transition-colors"
                      onClick={() => setOpen(false)}
                    >
                      Entrar
                    </Link>
                    <Link
                      href="/register"
                      className="flex items-center justify-center px-3 py-2.5 rounded-md text-sm font-medium bg-civic-amber text-white hover:bg-civic-amber/90 transition-colors mt-1"
                      onClick={() => setOpen(false)}
                    >
                      Cadastrar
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
