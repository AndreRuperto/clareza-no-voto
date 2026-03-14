import Link from "next/link";

interface FeedItemProps {
  data: string;
  politico_nome: string;
  politico_id: number;
  valor: string;
  descricao: string | null;
}

export function FeedItem({ data, politico_nome, politico_id, valor, descricao }: FeedItemProps) {
  return (
    <div className="border rounded p-4">
      <div className="flex justify-between items-start">
        <div>
          <Link
            href={`/politico/${politico_id}`}
            className="font-semibold text-blue-600 hover:underline"
          >
            {politico_nome}
          </Link>
          {descricao && <p className="text-sm text-gray-600 mt-1">{descricao}</p>}
        </div>
        <span className="text-sm text-gray-400 whitespace-nowrap">{data}</span>
      </div>
      {valor && (
        <p className="text-sm text-gray-500 mt-2">
          {isNaN(Number(valor))
            ? valor
            : `R$ ${Number(valor).toLocaleString("pt-BR", { minimumFractionDigits: 2 })}`}
        </p>
      )}
    </div>
  );
}
