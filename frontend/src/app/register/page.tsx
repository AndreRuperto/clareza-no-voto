"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { AuthForm } from "@/components/auth-form";
import { useAuth } from "@/lib/auth";
import { loginUser, registerUser } from "@/lib/api";

export default function RegisterPage() {
  const { login } = useAuth();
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
    const result = await loginUser({ email: data.email, senha: data.senha });
    login(result.access_token, result.refresh_token);
    router.push("/dashboard");
  }

  return (
    <div>
      <AuthForm
        title="Criar Conta"
        onSubmit={handleRegister}
        showNome
        submitLabel="Cadastrar"
      />
      <p className="text-center text-sm text-gray-500 mt-4">
        Ja tem conta?{" "}
        <Link href="/login" className="text-blue-600 hover:underline">
          Entrar
        </Link>
      </p>
    </div>
  );
}
