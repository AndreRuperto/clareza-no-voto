import { defineConfig, devices } from "@playwright/test";

// Smoke contra o build de produção do Next. A API é falsa: o build aponta para http://api.test e cada teste
// responde as chamadas com page.route, então o smoke não depende do back-end nem do banco.
const PORTA = 3107;

export default defineConfig({
  testDir: "./e2e",
  timeout: 30_000,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? "github" : "list",
  use: { baseURL: `http://127.0.0.1:${PORTA}`, trace: "retain-on-failure" },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"] } },
    { name: "celular", use: { ...devices["Pixel 7"] } },
  ],
  webServer: {
    command: `npx next start -p ${PORTA} -H 127.0.0.1`,
    url: `http://127.0.0.1:${PORTA}/busca`,
    // Sempre sobe o build atual: reaproveitar um servidor no ar testaria código velho ou o next dev
    reuseExistingServer: false,
    timeout: 120_000,
  },
});
