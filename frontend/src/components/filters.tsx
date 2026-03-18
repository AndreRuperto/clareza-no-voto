"use client";

import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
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
  onEstadoChange: (v: string | null) => void;
  onPartidoChange: (v: string | null) => void;
  onCasaChange: (v: string | null) => void;
}

export function Filters({
  estado,
  partido,
  casa,
  onEstadoChange,
  onPartidoChange,
  onCasaChange,
}: FiltersProps) {
  const hasAnyFilter = estado !== "all" || partido !== "all" || casa !== "all";

  function clearAll() {
    onEstadoChange("all");
    onPartidoChange("all");
    onCasaChange("all");
  }

  return (
    <div className="flex flex-wrap items-end gap-4">
      {/* Estado */}
      <div className="flex flex-col gap-1">
        <label className="text-xs font-medium text-muted-foreground">Estado</label>
        <Select value={estado} onValueChange={onEstadoChange}>
          <SelectTrigger className="w-[120px] focus:ring-civic-blue">
            <SelectValue placeholder="Estado" />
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
            <SelectValue placeholder="Partido" />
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
            <SelectValue placeholder="Casa" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">Todas</SelectItem>
            <SelectItem value="camara">Câmara</SelectItem>
            <SelectItem value="senado">Senado</SelectItem>
          </SelectContent>
        </Select>
      </div>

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
