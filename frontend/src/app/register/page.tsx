"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { AuthForm } from "@/components/auth-form";
import { registerUser } from "@/lib/api";

export default function RegisterPage() {
  const router = useRouter();

  async function handleRegister(data: {
    email: string;
    senha: string;
    nome?: string;
  }) {
    await registerUser({
      email: data.email,
      senha: data.senha,
      nome: data.nome || "",
    });
    router.push("/login?registered=1");
  }

  return (
    <AuthForm
      title="Criar conta"
      description="Cadastre-se para acompanhar seus políticos"
      onSubmit={handleRegister}
      showNome
      showConfirmSenha
      submitLabel="Criar conta"
      footer={
        <span className="text-muted-foreground">
          Já tem conta?{" "}
          <Link
            href="/login"
            className="font-medium text-primary underline-offset-4 hover:underline"
          >
            Entre
          </Link>
        </span>
      }
    />
  );
}
