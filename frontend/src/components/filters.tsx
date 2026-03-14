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
  return (
    <div className="flex flex-wrap gap-3">
      <Select value={estado} onValueChange={onEstadoChange}>
        <SelectTrigger className="w-[120px]">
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

      <Select value={partido} onValueChange={onPartidoChange}>
        <SelectTrigger className="w-[140px]">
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

      <Select value={casa} onValueChange={onCasaChange}>
        <SelectTrigger className="w-[140px]">
          <SelectValue placeholder="Casa" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="all">Todas</SelectItem>
          <SelectItem value="camara">Camara</SelectItem>
          <SelectItem value="senado">Senado</SelectItem>
        </SelectContent>
      </Select>
    </div>
  );
}
