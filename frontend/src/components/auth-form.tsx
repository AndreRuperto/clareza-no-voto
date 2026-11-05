"use client";

import { useState } from "react";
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
    <div className="min-h-screen flex">
      {/* Left panel — civic-blue with branding (hidden on mobile) */}
      <div className="hidden lg:flex lg:w-1/2 bg-civic-faixa hero-pattern flex-col justify-center items-center px-12">
        <div className="animate-fade-in text-center max-w-md">
          <h2 className="text-4xl font-bold text-white tracking-tight mb-4">
            Clareza no Voto
          </h2>
          <p className="text-civic-faixa-suave text-lg leading-relaxed">
            Transparência política ao alcance de todos. Acompanhe gastos,
            presença e votações dos parlamentares brasileiros.
          </p>
          {/* Abstract pattern dots */}
          <div className="flex justify-center gap-2 mt-10">
            <span className="w-2 h-2 rounded-full bg-civic-amber" />
            <span className="w-2 h-2 rounded-full bg-white/40" />
            <span className="w-2 h-2 rounded-full bg-white/20" />
          </div>
        </div>
      </div>

      {/* Right panel — form */}
      <div className="flex-1 flex items-center justify-center bg-civic-warm-bg px-6 py-12">
        <div className="w-full max-w-md animate-fade-in">
          {/* Mobile branding */}
          <div className="lg:hidden mb-8 text-center">
            <h2 className="text-2xl font-bold text-civic-blue tracking-tight">
              Clareza no Voto
            </h2>
          </div>

          <h1 className="text-2xl font-bold text-foreground">{title}</h1>
          {description && (
            <p className="text-muted-foreground mt-1 mb-6">{description}</p>
          )}

          {/* Success banner */}
          {successMessage && (
            <div className="mb-4 rounded-lg border border-civic-green/30 bg-civic-green-light p-3 text-sm text-civic-green">
              {successMessage}
            </div>
          )}

          <form onSubmit={handleSubmit} className="flex flex-col gap-4">
            {showNome && (
              <div className="flex flex-col gap-1.5">
                <label
                  htmlFor="nome"
                  className="text-sm font-medium text-foreground"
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
                  className="w-full px-4 py-2.5 rounded-lg border border-border bg-card text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-civic-blue transition-shadow"
                />
              </div>
            )}

            <div className="flex flex-col gap-1.5">
              <label
                htmlFor="email"
                className="text-sm font-medium text-foreground"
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
                className="w-full px-4 py-2.5 rounded-lg border border-border bg-card text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-civic-blue transition-shadow"
              />
            </div>

            <div className="flex flex-col gap-1.5">
              <label
                htmlFor="senha"
                className="text-sm font-medium text-foreground"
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
                  minLength={6}
                  autoComplete={
                    showConfirmSenha ? "new-password" : "current-password"
                  }
                  className="w-full px-4 py-2.5 pr-11 rounded-lg border border-border bg-card text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-civic-blue transition-shadow"
                />
                <button
                  type="button"
                  onClick={() => setShowSenha(!showSenha)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground transition-colors"
                  tabIndex={-1}
                >
                  {showSenha ? <EyeOff className="w-4.5 h-4.5" /> : <Eye className="w-4.5 h-4.5" />}
                </button>
              </div>
            </div>

            {showConfirmSenha && (
              <div className="flex flex-col gap-1.5">
                <label
                  htmlFor="confirmar-senha"
                  className="text-sm font-medium text-foreground"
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
                    minLength={6}
                    autoComplete="new-password"
                    className="w-full px-4 py-2.5 pr-11 rounded-lg border border-border bg-card text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-civic-blue transition-shadow"
                  />
                  <button
                    type="button"
                    onClick={() => setShowConfirm(!showConfirm)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground transition-colors"
                    tabIndex={-1}
                  >
                    {showConfirm ? <EyeOff className="w-4.5 h-4.5" /> : <Eye className="w-4.5 h-4.5" />}
                  </button>
                </div>
              </div>
            )}

            {/* Error */}
            {error && (
              <div className="rounded-lg border border-civic-red/30 bg-civic-red-light p-3 text-sm text-civic-red">
                {error}
              </div>
            )}

            {/* Submit */}
            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 rounded-lg bg-civic-acao text-white font-semibold text-sm hover:bg-civic-acao/90 transition-colors disabled:opacity-50 disabled:cursor-not-allowed mt-2"
            >
              {loading ? "Aguarde..." : submitLabel}
            </button>
          </form>

          {/* Social login */}
          <div className="mt-8">
            <div className="relative">
              <div className="absolute inset-0 flex items-center">
                <span className="w-full border-t border-border" />
              </div>
              <div className="relative flex justify-center text-xs uppercase">
                <span className="bg-civic-warm-bg px-2 text-muted-foreground">
                  ou continue com
                </span>
              </div>
            </div>

            <div className="mt-4 grid grid-cols-2 gap-3">
              <button
                type="button"
                disabled
                title="Em breve"
                className="flex items-center justify-center gap-2 w-full py-2.5 rounded-lg border border-border bg-card text-sm text-muted-foreground hover:bg-civic-warm-50 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <svg className="size-4" viewBox="0 0 24 24">
                  <path
                    d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92a5.06 5.06 0 0 1-2.2 3.32v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.1z"
                    fill="#4285F4"
                  />
                  <path
                    d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
                    fill="#34A853"
                  />
                  <path
                    d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"
                    fill="#FBBC05"
                  />
                  <path
                    d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"
                    fill="#EA4335"
                  />
                </svg>
                Google
              </button>
              <button
                type="button"
                disabled
                title="Em breve"
                className="flex items-center justify-center gap-2 w-full py-2.5 rounded-lg border border-border bg-card text-sm text-muted-foreground hover:bg-civic-warm-50 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <svg className="size-4" fill="currentColor" viewBox="0 0 24 24">
                  <path d="M12 0c-6.626 0-12 5.373-12 12 0 5.302 3.438 9.8 8.207 11.387.599.111.793-.261.793-.577v-2.234c-3.338.726-4.033-1.416-4.033-1.416-.546-1.387-1.333-1.756-1.333-1.756-1.089-.745.083-.729.083-.729 1.205.084 1.839 1.237 1.839 1.237 1.07 1.834 2.807 1.304 3.492.997.107-.775.418-1.305.762-1.604-2.665-.305-5.467-1.334-5.467-5.931 0-1.311.469-2.381 1.236-3.221-.124-.303-.535-1.524.117-3.176 0 0 1.008-.322 3.301 1.23.957-.266 1.983-.399 3.003-.404 1.02.005 2.047.138 3.006.404 2.291-1.552 3.297-1.23 3.297-1.23.653 1.653.242 2.874.118 3.176.77.84 1.235 1.911 1.235 3.221 0 4.609-2.807 5.624-5.479 5.921.43.372.823 1.102.823 2.222v3.293c0 .319.192.694.801.576 4.765-1.589 8.199-6.086 8.199-11.386 0-6.627-5.373-12-12-12z" />
                </svg>
                GitHub
              </button>
            </div>
            <p className="mt-2 text-center text-xs text-muted-foreground">
              Login social em breve
            </p>
          </div>

          {/* Footer link */}
          {footer && (
            <div className="mt-6 text-center text-sm">{footer}</div>
          )}
        </div>
      </div>
    </div>
  );
}
