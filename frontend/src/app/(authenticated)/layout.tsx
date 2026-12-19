"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { Navbar } from "@/components/navbar";
import { useAuth } from "@/lib/auth";

export default function AuthenticatedLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const { isAuthenticated, pronto } = useAuth();
  const router = useRouter();

  useEffect(() => {
    // Antes de ler o token salvo, isAuthenticated ainda é false para quem está logado
    if (pronto && !isAuthenticated) {
      router.push("/login");
    }
  }, [pronto, isAuthenticated, router]);

  if (!isAuthenticated) return null;

  return (
    <>
      <Navbar />
      {children}
    </>
  );
}
