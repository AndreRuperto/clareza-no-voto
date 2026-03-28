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
          <label className="text-xs font-medium text-muted-foreground">Nome</label>
          <input
            type="text"
            value={nome || ""}
            onChange={(e) => onNomeChange(e.target.value)}
            placeholder="Buscar político..."
            className="w-[180px] px-3 py-2 rounded-lg border border-border bg-white text-sm text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-civic-blue transition-shadow"
          />
        </div>
      )}

      {/* Estado */}
      <div className="flex flex-col gap-1">
        <label className="text-xs font-medium text-muted-foreground">Estado</label>
        <Select value={estado} onValueChange={onEstadoChange}>
          <SelectTrigger className="w-[120px] focus:ring-civic-blue">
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
        <label className="text-xs font-medium text-muted-foreground">Partido</label>
        <Select value={partido} onValueChange={onPartidoChange}>
          <SelectTrigger className="w-[150px] focus:ring-civic-blue">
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

      {/* Casa */}
      <div className="flex flex-col gap-1">
        <label className="text-xs font-medium text-muted-foreground">Casa</label>
        <Select value={casa} onValueChange={onCasaChange}>
          <SelectTrigger className="w-[140px] focus:ring-civic-blue">
            <span>{casa === "all" ? "Todas" : casa === "camara" ? "Câmara" : "Senado"}</span>
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">Todas</SelectItem>
            <SelectItem value="camara">Câmara</SelectItem>
            <SelectItem value="senado">Senado</SelectItem>
          </SelectContent>
        </Select>
      </div>

      {/* Cargo */}
      {onCargoChange && (
        <div className="flex flex-col gap-1">
          <label className="text-xs font-medium text-muted-foreground">Cargo</label>
          <Select value={cargo || "all"} onValueChange={onCargoChange}>
            <SelectTrigger className="w-[140px] focus:ring-civic-blue">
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
              <SelectItem value="vereador">Vereador</SelectItem>
            </SelectContent>
          </Select>
        </div>
      )}

      {/* Clear filters */}
      {hasAnyFilter && (
        <button
          onClick={clearAll}
          className="text-sm text-civic-blue-light hover:text-civic-blue underline underline-offset-2 transition-colors pb-1.5"
        >
          Limpar filtros
        </button>
      )}
    </div>
  );
}
