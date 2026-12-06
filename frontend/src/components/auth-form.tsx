"use client";

import { useState } from "react";
import Link from "next/link";
import { Marca } from "@/components/marca";
import { Eye, EyeOff } from "lucide-react";

interface AuthFormProps {
  title: string;
  description?: string;
  onSubmit: (data: {
    email: string;
    senha: string;
    nome?: string;
  }) => Promise<void>;
  showNome?: boolean;
  showConfirmSenha?: boolean;
  submitLabel: string;
  successMessage?: string | null;
  footer?: React.ReactNode;
}

export function AuthForm({
  title,
  description,
  onSubmit,
  showNome,
  showConfirmSenha,
  submitLabel,
  successMessage,
  footer,
}: AuthFormProps) {
  const [email, setEmail] = useState("");
  const [senha, setSenha] = useState("");
  const [confirmarSenha, setConfirmarSenha] = useState("");
  const [nome, setNome] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [showSenha, setShowSenha] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");

    if (showConfirmSenha && senha !== confirmarSenha) {
      setError("As senhas não coincidem.");
      return;
    }

    setLoading(true);
    try {
      await onSubmit({ email, senha, ...(showNome ? { nome } : {}) });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erro inesperado");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex min-h-screen flex-col items-center bg-papel px-4 pb-12 pt-8 sm:pt-16">
      <Link href="/" aria-label="Clareza no Voto, página inicial" className="rounded-md">
        <Marca />
      </Link>
      <div className="mt-8 w-full max-w-md rounded-xl border border-filete bg-folha p-6 sm:p-8">
          <h1 className="text-[28px] font-extrabold leading-tight tracking-tight text-tinta">{title}</h1>
          {description && (
            <p className="mb-6 mt-1 text-tinta-2">{description}</p>
          )}

          {/* Success banner */}
          {successMessage && (
            <div role="status" className="mb-4 rounded-lg bg-azul-doc-claro p-3 text-sm text-azul-doc">
              {successMessage}
            </div>
          )}

          <form onSubmit={handleSubmit} className="flex flex-col gap-4">
            {showNome && (
              <div className="flex flex-col gap-1.5">
                <label
                  htmlFor="nome"
                  className="text-sm font-semibold text-tinta"
                >
                  Nome
                </label>
                <input
                  id="nome"
                  placeholder="Seu nome completo"
                  value={nome}
                  onChange={(e) => setNome(e.target.value)}
                  required
                  autoComplete="name"
                  className="min-h-12 w-full rounded-lg border border-input bg-folha px-4 text-base text-tinta placeholder:text-tinta-2"
                />
              </div>
            )}

            <div className="flex flex-col gap-1.5">
              <label
                htmlFor="email"
                className="text-sm font-semibold text-tinta"
              >
                Email
              </label>
              <input
                id="email"
                type="email"
                placeholder="seu@email.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                autoComplete="email"
                className="min-h-12 w-full rounded-lg border border-input bg-folha px-4 text-base text-tinta placeholder:text-tinta-2"
              />
            </div>

            <div className="flex flex-col gap-1.5">
              <label
                htmlFor="senha"
                className="text-sm font-semibold text-tinta"
              >
                Senha
              </label>
              <div className="relative">
                <input
                  id="senha"
                  type={showSenha ? "text" : "password"}
                  placeholder="Sua senha"
                  value={senha}
                  onChange={(e) => setSenha(e.target.value)}
                  required
                  minLength={showConfirmSenha ? 8 : undefined}
                  autoComplete={
                    showConfirmSenha ? "new-password" : "current-password"
                  }
                  className="min-h-12 w-full rounded-lg border border-input bg-folha pl-4 pr-12 text-base text-tinta placeholder:text-tinta-2"
                />
                <button
                  type="button"
                  onClick={() => setShowSenha(!showSenha)}
                  aria-label={showSenha ? "Esconder senha" : "Mostrar senha"}
                  aria-pressed={showSenha}
                  className="absolute right-0.5 top-1/2 flex size-11 -translate-y-1/2 items-center justify-center rounded-md text-tinta-2 hover:text-tinta"
                >
                  {showSenha ? <EyeOff aria-hidden className="size-[18px]" /> : <Eye aria-hidden className="size-[18px]" />}
                </button>
              </div>
            </div>

            {showConfirmSenha && (
              <div className="flex flex-col gap-1.5">
                <label
                  htmlFor="confirmar-senha"
                  className="text-sm font-semibold text-tinta"
                >
                  Confirmar senha
                </label>
                <div className="relative">
                  <input
                    id="confirmar-senha"
                    type={showConfirm ? "text" : "password"}
                    placeholder="Repita a senha"
                    value={confirmarSenha}
                    onChange={(e) => setConfirmarSenha(e.target.value)}
                    required
                    minLength={8}
                    autoComplete="new-password"
                    className="min-h-12 w-full rounded-lg border border-input bg-folha pl-4 pr-12 text-base text-tinta placeholder:text-tinta-2"
                  />
                  <button
                    type="button"
                    onClick={() => setShowConfirm(!showConfirm)}
                    aria-label={showConfirm ? "Esconder a confirmação da senha" : "Mostrar a confirmação da senha"}
                    aria-pressed={showConfirm}
                    className="absolute right-0.5 top-1/2 flex size-11 -translate-y-1/2 items-center justify-center rounded-md text-tinta-2 hover:text-tinta"
                  >
                    {showConfirm ? <EyeOff aria-hidden className="size-[18px]" /> : <Eye aria-hidden className="size-[18px]" />}
                  </button>
                </div>
              </div>
            )}

            {/* Error */}
            {error && (
              <div role="alert" className="rounded-lg bg-tijolo-claro p-3 text-sm text-tijolo">
                {error}
              </div>
            )}

            {/* Submit */}
            <button
              type="submit"
              disabled={loading}
              className="mt-2 min-h-12 w-full rounded-lg bg-tinta text-[15px] font-semibold text-folha hover:bg-tinta/90 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {loading ? "Aguarde…" : submitLabel}
            </button>
          </form>

          {/* Footer link */}
          {footer && (
            <div className="mt-6 text-center text-sm text-tinta-2">{footer}</div>
          )}
      </div>
    </div>
  );
}
