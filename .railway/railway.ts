// Configuração do Backend e do Frontend no Railway (substitui backend/railway.toml e
// frontend/railway.toml, que o Railway deixa de ler em 01/01/2027). Motivo do recorte: ADR 007.
// Conferir: `railway config plan` · aplicar (muda produção e publica): `railway config apply`.
// No Windows, rodar pelo PowerShell: no Git Bash o SDK não acha a versão da CLI.
//
// Celery Worker, Postgres e Redis ficam fora de propósito e continuam no painel do Railway.
// Não aceitar o arquivo do `railway config migrate`: ele põe a checagem /health da API no
// worker, que não atende HTTP, e o deploy dele passaria a falhar.
// As variáveis também ficam fora (managed: false): segredos só no painel.
// Watch paths: merge que só muda documentação, testes ou scripts não publica nem acorda o site e a API.
// O do Celery Worker (/backend/**) fica no painel, em Settings > Build > Watch Paths.
import { defineRailway, github, project, service } from "railway/iac";

// Só os recursos declarados aqui pertencem a este arquivo; os demais não são tocados.
export const partial = "clareza-no-voto-web";

const REPO = "AndreRuperto/clareza-no-voto";
const REGIAO = "us-east4-eqdc4a";

export default defineRailway(() => {
  const backend = service("Backend", {
    source: github(REPO, { branch: "main", checkSuites: false, rootDirectory: "/backend" }),
    // Só publica quando o merge mexe em /backend. O padrão conta da raiz do repositório.
    build: { builder: "DOCKERFILE", dockerfilePath: "Dockerfile", watchPatterns: ["/backend/**"] },
    healthcheck: "/health",
    healthcheckTimeout: 120,
    preDeploy: [],
    deploy: {
      restartPolicyType: "ON_FAILURE",
      restartPolicyMaxRetries: 3,
      preDeployTimeoutSeconds: 120,
      sleepApplication: true, // dorme sem acesso; a rotina diária fica com o Celery Worker (ADR 010)
    },
    replicas: { [REGIAO]: 1 },
    networking: { privateNetworkEndpoint: "clareza-no-voto" },
  });

  const frontend = service("Frontend", {
    source: github(REPO, { branch: "main", checkSuites: false, rootDirectory: "/frontend" }),
    build: { builder: "DOCKERFILE", dockerfilePath: "Dockerfile", watchPatterns: ["/frontend/**"] },
    healthcheck: "/",
    healthcheckTimeout: 30,
    deploy: { restartPolicyType: "ON_FAILURE", restartPolicyMaxRetries: 3, sleepApplication: true },
    replicas: { [REGIAO]: 1 },
    networking: { privateNetworkEndpoint: "jubilant-adventure" },
  });

  return project("clareza-no-voto", {
    variables: { managed: false },
    resources: [backend, frontend],
  });
});
