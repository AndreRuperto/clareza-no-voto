import { useSyncExternalStore } from "react";

/** next/navigation com um endereço em memória: `replace` muda a tela, como no navegador. */
let endereco = "/";
const ouvintes = new Set<() => void>();
let params = new URLSearchParams();

export function irParaEndereco(url: string) {
  endereco = url;
  params = new URLSearchParams(url.split("?")[1] ?? "");
  ouvintes.forEach((f) => f());
}

export const enderecoAtual = () => endereco;

const assinar = (f: () => void) => {
  ouvintes.add(f);
  return () => { ouvintes.delete(f); };
};
const roteador = { replace: irParaEndereco, push: irParaEndereco };

export const useRouter = () => roteador;
export const useSearchParams = () => useSyncExternalStore(assinar, () => params);
export const usePathname = () => useSyncExternalStore(assinar, () => endereco.split("?")[0]);
