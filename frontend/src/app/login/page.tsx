"use client";

import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AuthForm } from "@/components/auth-form";
import { useAuth } from "@/lib/auth";
import { loginUser } from "@/lib/api";

function LoginContent() {
  const { login } = useAuth();
  const router = useRouter();
  const searchParams = useSearchParams();
  const registered = searchParams.get("registered") === "1";

  async function handleLogin(data: { email: string; senha: string }) {
    const result = await loginUser(data);
    login(result.access_token, result.refresh_token);
    router.push("/dashboard");
  }

  return (
    <AuthForm
      title="Entrar"
      description="Acesse sua conta para acompanhar políticos"
      onSubmit={handleLogin}
      submitLabel="Entrar"
      successMessage={
        registered ? "Conta criada com sucesso! Faça login para continuar." : null
      }
      footer={
        <span className="text-muted-foreground">
          Não tem conta?{" "}
          <Link
            href="/register"
            className="font-medium text-civic-blue hover:underline underline-offset-2"
          >
            Cadastre-se
          </Link>
        </span>
      }
    />
  );
}

export default function LoginPage() {
  return (
    <Suspense>
      <LoginContent />
    </Suspense>
  );
}
