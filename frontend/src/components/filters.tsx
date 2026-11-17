"use client";

import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
} from "@/components/ui/select";

const ESTADOS = [
  "AC","AL","AP","AM","BA","CE","DF","ES","GO","MA","MT","MS","MG",
  "PA","PB","PR","PE","PI","RJ","RN","RS","RO","RR","SC","SP","SE","TO",
];

const PARTIDOS = [
  "PT","PL","PP","MDB","PSDB","REPUBLICANOS","PSD","UNIÃO","PDT",
  "PSB","PODE","PSOL","PCdoB","NOVO","AVANTE","SOLIDARIEDADE",
];

interface FiltersProps {
  estado: string;
  partido: string;
  casa: string;
  cargo?: string;
  nome?: string;
  onEstadoChange: (v: string | null) => void;
  onPartidoChange: (v: string | null) => void;
  onCasaChange: (v: string | null) => void;
  onCargoChange?: (v: string | null) => void;
  onNomeChange?: (v: string) => void;
}

export function Filters({
  estado,
  partido,
  casa,
  cargo,
  nome,
  onEstadoChange,
  onPartidoChange,
  onCasaChange,
  onCargoChange,
  onNomeChange,
}: FiltersProps) {
  const hasAnyFilter = estado !== "all" || partido !== "all" || casa !== "all" || (cargo && cargo !== "all") || (nome && nome.length > 0);

  function clearAll() {
    onEstadoChange("all");
    onPartidoChange("all");
    onCasaChange("all");
    onCargoChange?.("all");
    onNomeChange?.("");
  }

  return (
    <div className="flex flex-wrap items-end gap-4">
      {/* Nome */}
      {onNomeChange && (
        <div className="flex flex-col gap-1">
          <label htmlFor="filtro-nome" className="text-[13px] font-semibold text-tinta">Nome</label>
          <input
            id="filtro-nome"
            type="search"
            value={nome || ""}
            onChange={(e) => onNomeChange(e.target.value)}
            placeholder="Nome do parlamentar"
            className="h-11 w-[200px] rounded-lg border border-input bg-folha px-3 text-[15px] text-tinta placeholder:text-tinta-2"
          />
        </div>
      )}

      {/* Estado */}
      <div className="flex flex-col gap-1">
        <span aria-hidden className="text-[13px] font-semibold text-tinta">Estado</span>
        <Select value={estado} onValueChange={onEstadoChange}>
          <SelectTrigger aria-label="Estado" className="w-[120px] bg-folha text-[15px] text-tinta data-[size=default]:h-11">
            <span>{estado === "all" ? "Todos" : estado}</span>
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">Todos</SelectItem>
            {ESTADOS.map((uf) => (
              <SelectItem key={uf} value={uf}>
                {uf}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {/* Partido */}
      <div className="flex flex-col gap-1">
        <span aria-hidden className="text-[13px] font-semibold text-tinta">Partido</span>
        <Select value={partido} onValueChange={onPartidoChange}>
          <SelectTrigger aria-label="Partido" className="w-[150px] bg-folha text-[15px] text-tinta data-[size=default]:h-11">
            <span>{partido === "all" ? "Todos" : partido}</span>
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">Todos</SelectItem>
            {PARTIDOS.map((p) => (
              <SelectItem key={p} value={p}>
                {p}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {/* Cargo */}
      {onCargoChange && (
        <div className="flex flex-col gap-1">
          <span aria-hidden className="text-[13px] font-semibold text-tinta">Cargo</span>
          <Select value={cargo || "all"} onValueChange={onCargoChange}>
            <SelectTrigger aria-label="Cargo" className="w-[140px] bg-folha text-[15px] text-tinta data-[size=default]:h-11">
              <span>
                {!cargo || cargo === "all"
                  ? "Todos"
                  : cargo.charAt(0).toUpperCase() + cargo.slice(1)}
              </span>
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">Todos</SelectItem>
              <SelectItem value="deputado">Deputado</SelectItem>
              <SelectItem value="senador">Senador</SelectItem>
            </SelectContent>
          </Select>
        </div>
      )}

      {/* Clear filters */}
      {hasAnyFilter && (
        <button
          onClick={clearAll}
          type="button"
          className="inline-flex min-h-11 items-center text-sm font-semibold text-azul-doc underline underline-offset-4"
        >
          Limpar filtros
        </button>
      )}
    </div>
  );
}
