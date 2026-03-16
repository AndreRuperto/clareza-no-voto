"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Menu } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from "@/components/ui/sheet";
import { useAuth } from "@/lib/auth";

export function Navbar() {
  const { isAuthenticated, logout } = useAuth();
  const router = useRouter();
  const [open, setOpen] = useState(false);

  function handleLogout() {
    logout();
    router.push("/");
  }

  return (
    <nav className="bg-white border-b shadow-sm sticky top-0 z-50">
      <div className="max-w-6xl mx-auto px-4 h-14 flex items-center justify-between">
        <Link href="/" className="text-xl font-bold text-blue-900">
          Clareza no Voto
        </Link>

        {/* Desktop menu */}
        <div className="hidden md:flex items-center gap-4">
          {isAuthenticated ? (
            <>
              <Link
                href="/dashboard"
                className="text-sm text-gray-700 hover:text-blue-700"
              >
                Dashboard
              </Link>
              <Link
                href="/feed"
                className="text-sm text-gray-700 hover:text-blue-700"
              >
                Feed
              </Link>
              <Link
                href="/busca"
                className="text-sm text-gray-700 hover:text-blue-700"
              >
                Buscar
              </Link>
              <Link
                href="/admin"
                className="text-sm text-gray-700 hover:text-blue-700"
              >
                Admin
              </Link>
              <Button variant="outline" size="sm" onClick={handleLogout}>
                Sair
              </Button>
            </>
          ) : (
            <>
              <Link href="/login">
                <Button variant="outline" size="sm">
                  Entrar
                </Button>
              </Link>
              <Link href="/register">
                <Button size="sm">Cadastrar</Button>
              </Link>
            </>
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
            <SheetContent side="right" className="w-64">
              <SheetHeader>
                <SheetTitle>Menu</SheetTitle>
              </SheetHeader>
              <div className="flex flex-col gap-3 px-4">
                {isAuthenticated ? (
                  <>
                    <Link
                      href="/dashboard"
                      className="text-gray-700 hover:text-blue-700"
                      onClick={() => setOpen(false)}
                    >
                      Dashboard
                    </Link>
                    <Link
                      href="/feed"
                      className="text-gray-700 hover:text-blue-700"
                      onClick={() => setOpen(false)}
                    >
                      Feed
                    </Link>
                    <Link
                      href="/busca"
                      className="text-gray-700 hover:text-blue-700"
                      onClick={() => setOpen(false)}
                    >
                      Buscar
                    </Link>
                    <Link
                      href="/admin"
                      className="text-gray-700 hover:text-blue-700"
                      onClick={() => setOpen(false)}
                    >
                      Admin
                    </Link>
                    <button
                      onClick={() => {
                        handleLogout();
                        setOpen(false);
                      }}
                      className="text-left text-red-600 hover:text-red-800"
                    >
                      Sair
                    </button>
                  </>
                ) : (
                  <>
                    <Link
                      href="/login"
                      className="text-gray-700 hover:text-blue-700"
                      onClick={() => setOpen(false)}
                    >
                      Entrar
                    </Link>
                    <Link
                      href="/register"
                      className="text-gray-700 hover:text-blue-700"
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
