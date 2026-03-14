"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { AuthForm } from "@/components/auth-form";
import { useAuth } from "@/lib/auth";
import { loginUser } from "@/lib/api";

export default function LoginPage() {
  const { login } = useAuth();
  const router = useRouter();

  async function handleLogin(data: { email: string; senha: string }) {
    const result = await loginUser(data);
    login(result.access_token, result.refresh_token);
    router.push("/dashboard");
  }

  return (
    <div>
      <AuthForm
        title="Entrar"
        onSubmit={handleLogin}
        submitLabel="Entrar"
      />
      <p className="text-center text-sm text-gray-500 mt-4">
        Nao tem conta?{" "}
        <Link href="/register" className="text-blue-600 hover:underline">
          Cadastre-se
        </Link>
      </p>
    </div>
  );
}
