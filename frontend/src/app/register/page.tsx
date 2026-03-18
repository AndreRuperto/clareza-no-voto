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
      submitLabel="Cadastrar"
      footer={
        <span className="text-muted-foreground">
          Já tem conta?{" "}
          <Link
            href="/login"
            className="font-medium text-civic-blue hover:underline underline-offset-2"
          >
            Entrar
          </Link>
        </span>
      }
    />
  );
}
