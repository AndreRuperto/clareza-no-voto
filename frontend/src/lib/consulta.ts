/**
 * Resultado de uma consulta a uma fonte: o que ela respondeu, ou a falha.
 * Lista vazia quer dizer "a fonte respondeu e não há nada"; falha quer dizer "não sabemos".
 * As duas nunca podem virar a mesma coisa na tela.
 */
export type Consulta<T> = { ok: true; dados: T } | { ok: false };

export function consultar<T>(promessa: Promise<T>): Promise<Consulta<T>> {
  return promessa.then(
    (dados) => ({ ok: true as const, dados }),
    () => ({ ok: false as const }),
  );
}
