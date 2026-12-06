import { expect, test } from "@playwright/test";

const POLITICOS = [
  { id: 1, nome: "Tabata Amaral", partido: "PSB", estado: "SP", municipio: null, cargo_atual: "deputado", foto_url: null },
  { id: 2, nome: "Tabata Silva", partido: "PT", estado: "BA", municipio: null, cargo_atual: "senador", foto_url: null },
];

test.beforeEach(async ({ page }) => {
  // Tudo que for para a API falsa responde vazio, menos o que o teste precisa
  await page.route("http://api.teste/**", async (route) => {
    const url = new URL(route.request().url());
    // a página manda o texto digitado no parâmetro "nome"
    const nome = (url.searchParams.get("nome") ?? "").toLowerCase();
    const achados = POLITICOS.filter((p) => p.nome.toLowerCase().includes(nome));
    if (url.pathname === "/politicos/total") return route.fulfill({ json: { total: achados.length } });
    if (url.pathname === "/politicos") return route.fulfill({ json: achados });
    if (url.pathname === "/politicos/opcoes") {
      return route.fulfill({ json: { cargos: [], partidos: [] } });
    }
    return route.fulfill({ json: [] });
  });
});

test("busca por nome mostra os resultados e leva à ficha", async ({ page }) => {
  await page.goto("/busca");
  const campo = page.getByLabel("Nome", { exact: true });
  const pedido = page.waitForRequest((r) => new URL(r.url()).searchParams.get("nome") === "Tabata");
  await campo.fill("Tabata");

  await expect(page).toHaveURL(/q=Tabata/);
  await pedido;
  const amaral = page.getByRole("link", { name: /Tabata Amaral/ });
  await expect(amaral).toBeVisible();
  await expect(page.getByRole("link", { name: /Tabata Silva/ })).toBeVisible();
  await expect(amaral).toHaveAttribute("href", "/politico/1");
});

test("busca sem resultado diz que não achou ninguém", async ({ page }) => {
  await page.goto("/busca?q=Ninguem");
  await expect(page.getByRole("link", { name: /Tabata/ })).toHaveCount(0);
  await expect(page.getByText("Ninguém com esse nome")).toBeVisible();
});
