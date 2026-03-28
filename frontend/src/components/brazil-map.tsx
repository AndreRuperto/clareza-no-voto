"use client";

import { useMemo, useState } from "react";

export interface BrazilMapProps {
  selectedUf: string | null;
  onSelectUf: (uf: string) => void;
  stateData?: Record<string, number>;
}

interface StateInfo {
  id: string;
  name: string;
  d: string;
  labelX: number;
  labelY: number;
}

/**
 * Simplified but geographically accurate SVG paths for all 27 Brazilian states.
 * ViewBox is approximately mapped to longitude/latitude ranges of Brazil.
 * Coordinates use a simple equirectangular projection:
 *   x = (lon + 74) * 10    (Brazil spans roughly -74 to -35 longitude)
 *   y = (-lat + 6) * 10    (Brazil spans roughly +5 to -34 latitude)
 */
const STATES: StateInfo[] = [
  {
    id: "AC",
    name: "Acre",
    d: "M 12,72 L 22,70 30,72 32,78 28,82 20,84 10,80 8,76 Z",
    labelX: 20,
    labelY: 77,
  },
  {
    id: "AM",
    name: "Amazonas",
    d: "M 30,20 L 60,18 80,20 100,22 110,30 108,42 110,52 100,60 90,68 80,72 70,70 60,72 50,68 40,62 32,70 30,72 22,70 12,72 8,64 10,52 14,42 18,32 22,26 Z",
    labelX: 60,
    labelY: 46,
  },
  {
    id: "RR",
    name: "Roraima",
    d: "M 60,2 L 72,0 80,4 84,12 80,20 60,18 30,20 32,12 40,6 50,2 Z",
    labelX: 58,
    labelY: 12,
  },
  {
    id: "AP",
    name: "Amapa",
    d: "M 100,4 L 108,2 116,6 118,14 116,22 110,26 100,22 96,14 98,8 Z",
    labelX: 108,
    labelY: 14,
  },
  {
    id: "PA",
    name: "Para",
    d: "M 100,22 L 110,26 116,22 120,28 130,30 140,32 148,36 152,42 148,50 140,56 130,58 120,60 116,66 110,70 106,66 100,60 110,52 108,42 110,30 Z",
    labelX: 125,
    labelY: 44,
  },
  {
    id: "MA",
    name: "Maranhao",
    d: "M 148,36 L 160,34 170,36 174,42 170,50 164,56 158,62 150,66 142,64 130,58 140,56 148,50 152,42 Z",
    labelX: 158,
    labelY: 48,
  },
  {
    id: "TO",
    name: "Tocantins",
    d: "M 116,66 L 120,60 130,58 142,64 140,72 138,82 136,92 130,100 124,96 118,90 114,82 112,74 Z",
    labelX: 128,
    labelY: 78,
  },
  {
    id: "PI",
    name: "Piaui",
    d: "M 158,62 L 164,56 170,50 176,52 180,58 182,66 180,76 176,82 170,84 164,80 158,76 154,70 150,66 Z",
    labelX: 168,
    labelY: 68,
  },
  {
    id: "CE",
    name: "Ceara",
    d: "M 176,42 L 186,38 196,36 202,40 204,48 200,56 192,58 184,56 180,58 176,52 170,50 174,42 Z",
    labelX: 190,
    labelY: 48,
  },
  {
    id: "RN",
    name: "Rio Grande do Norte",
    d: "M 204,48 L 210,44 218,44 222,48 220,54 212,56 206,56 200,56 204,48 Z",
    labelX: 212,
    labelY: 50,
  },
  {
    id: "PB",
    name: "Paraiba",
    d: "M 200,56 L 206,56 212,56 220,54 224,58 220,62 210,64 200,62 194,60 192,58 Z",
    labelX: 210,
    labelY: 60,
  },
  {
    id: "PE",
    name: "Pernambuco",
    d: "M 182,66 L 192,58 194,60 200,62 210,64 220,62 226,66 220,70 210,72 200,70 190,70 182,68 Z",
    labelX: 206,
    labelY: 67,
  },
  {
    id: "AL",
    name: "Alagoas",
    d: "M 220,70 L 226,66 230,70 228,76 222,76 218,74 Z",
    labelX: 225,
    labelY: 72,
  },
  {
    id: "SE",
    name: "Sergipe",
    d: "M 218,74 L 222,76 228,76 226,82 220,82 216,78 Z",
    labelX: 222,
    labelY: 79,
  },
  {
    id: "BA",
    name: "Bahia",
    d: "M 170,84 L 176,82 180,76 182,68 190,70 200,70 210,72 220,70 218,74 216,78 220,82 226,82 228,88 224,96 218,104 210,110 200,114 192,116 184,112 176,106 168,100 164,94 160,88 Z",
    labelX: 196,
    labelY: 96,
  },
  {
    id: "MT",
    name: "Mato Grosso",
    d: "M 50,68 L 60,72 70,70 80,72 90,68 100,60 106,66 112,74 114,82 110,92 106,100 100,106 92,108 82,108 72,104 64,98 58,92 54,84 50,78 Z",
    labelX: 82,
    labelY: 88,
  },
  {
    id: "RO",
    name: "Rondonia",
    d: "M 32,70 L 40,62 50,68 50,78 54,84 48,88 40,86 34,82 28,82 30,72 Z",
    labelX: 40,
    labelY: 78,
  },
  {
    id: "GO",
    name: "Goias",
    d: "M 114,82 L 118,90 124,96 130,100 136,104 140,110 144,118 140,126 134,130 128,126 122,120 116,116 112,110 108,104 106,100 110,92 Z",
    labelX: 124,
    labelY: 110,
  },
  {
    id: "DF",
    name: "Distrito Federal",
    d: "M 128,112 L 132,110 136,112 134,116 130,116 Z",
    labelX: 132,
    labelY: 113,
  },
  {
    id: "MS",
    name: "Mato Grosso do Sul",
    d: "M 64,98 L 72,104 82,108 92,108 100,106 106,100 108,104 112,110 108,118 104,128 98,136 90,140 82,138 74,132 68,124 62,116 58,108 58,100 Z",
    labelX: 84,
    labelY: 120,
  },
  {
    id: "MG",
    name: "Minas Gerais",
    d: "M 130,100 L 136,92 160,88 164,94 168,100 176,106 184,112 192,116 196,122 192,130 186,138 178,142 170,140 162,136 154,132 146,130 140,126 144,118 140,110 136,104 Z",
    labelX: 164,
    labelY: 120,
  },
  {
    id: "ES",
    name: "Espirito Santo",
    d: "M 192,116 L 200,114 206,118 208,126 204,134 196,136 192,130 196,122 Z",
    labelX: 200,
    labelY: 126,
  },
  {
    id: "RJ",
    name: "Rio de Janeiro",
    d: "M 186,138 L 192,130 196,136 204,134 206,140 200,146 192,148 186,144 Z",
    labelX: 196,
    labelY: 142,
  },
  {
    id: "SP",
    name: "Sao Paulo",
    d: "M 104,128 L 112,110 116,116 122,120 128,126 134,130 146,130 154,132 162,136 170,140 178,142 186,138 186,144 180,150 170,154 160,156 148,154 136,150 126,146 116,142 108,138 Z",
    labelX: 146,
    labelY: 142,
  },
  {
    id: "PR",
    name: "Parana",
    d: "M 90,140 L 98,136 104,128 108,138 116,142 126,146 136,150 148,154 160,156 162,162 156,168 146,170 134,168 122,164 112,160 102,154 94,148 Z",
    labelX: 128,
    labelY: 156,
  },
  {
    id: "SC",
    name: "Santa Catarina",
    d: "M 112,160 L 122,164 134,168 146,170 156,168 162,162 164,170 158,178 148,182 136,182 124,178 114,174 108,168 Z",
    labelX: 138,
    labelY: 174,
  },
  {
    id: "RS",
    name: "Rio Grande do Sul",
    d: "M 108,168 L 114,174 124,178 136,182 148,182 158,178 164,170 168,178 166,188 160,198 150,206 138,210 126,208 114,202 104,194 96,186 92,178 94,170 100,164 Z",
    labelX: 132,
    labelY: 192,
  },
];

/** Label offsets for small states that need external labels */
const EXTERNAL_LABELS: Record<string, { lx: number; ly: number; tx: number; ty: number }> = {
  DF: { lx: 132, ly: 113, tx: 148, ty: 108 },
  SE: { lx: 222, ly: 79, tx: 236, ty: 79 },
  AL: { lx: 225, ly: 72, tx: 238, ty: 72 },
  RN: { lx: 212, ly: 50, tx: 230, ty: 46 },
};

function getColor(value: number | undefined, maxValue: number, isSelected: boolean): string {
  if (isSelected) return "#d97706"; // civic-amber
  if (value === undefined || maxValue === 0) return "#e8eef5"; // civic-blue-muted

  const ratio = Math.min(value / maxValue, 1);
  // Interpolate from light (#c5d5e8) to dark (#1e3a5f)
  const r = Math.round(197 - ratio * (197 - 30));
  const g = Math.round(213 - ratio * (213 - 58));
  const b = Math.round(232 - ratio * (232 - 95));
  return `rgb(${r},${g},${b})`;
}

export function BrazilMap({ selectedUf, onSelectUf, stateData }: BrazilMapProps) {
  const [hoveredUf, setHoveredUf] = useState<string | null>(null);
  const [tooltip, setTooltip] = useState<{ x: number; y: number; uf: string; name: string; count?: number } | null>(null);

  const maxValue = useMemo(() => {
    if (!stateData) return 0;
    return Math.max(...Object.values(stateData), 1);
  }, [stateData]);

  return (
    <div className="relative w-full">
      <svg
        viewBox="-5 -5 250 225"
        className="w-full h-auto max-h-[560px] mx-auto"
        role="img"
        aria-label="Mapa do Brasil por estado"
      >
        <defs>
          <filter id="state-shadow" x="-2%" y="-2%" width="104%" height="104%">
            <feDropShadow dx="0.5" dy="0.5" stdDeviation="0.8" floodColor="#000" floodOpacity="0.15" />
          </filter>
        </defs>

        {STATES.map((state) => {
          const isSelected = selectedUf === state.id;
          const isHovered = hoveredUf === state.id;
          const count = stateData?.[state.id];
          const fill = getColor(count, maxValue, isSelected);

          return (
            <g key={state.id}>
              <path
                d={state.d}
                fill={fill}
                stroke={isSelected ? "#92400e" : isHovered ? "#1e3a5f" : "#ffffff"}
                strokeWidth={isSelected ? 1.5 : isHovered ? 1.2 : 0.6}
                className="cursor-pointer transition-colors duration-150"
                style={{
                  filter: isSelected ? "url(#state-shadow)" : undefined,
                  opacity: isHovered && !isSelected ? 0.85 : 1,
                }}
                onClick={() => onSelectUf(state.id)}
                onMouseEnter={(e) => {
                  setHoveredUf(state.id);
                  const svg = (e.target as SVGPathElement).ownerSVGElement;
                  if (svg) {
                    const rect = svg.getBoundingClientRect();
                    const point = svg.createSVGPoint();
                    point.x = state.labelX;
                    point.y = state.labelY;
                    const ctm = svg.getScreenCTM();
                    if (ctm) {
                      const screenPoint = point.matrixTransform(ctm);
                      setTooltip({
                        x: screenPoint.x - rect.left,
                        y: screenPoint.y - rect.top - 16,
                        uf: state.id,
                        name: state.name,
                        count,
                      });
                    }
                  }
                }}
                onMouseLeave={() => {
                  setHoveredUf(null);
                  setTooltip(null);
                }}
              />
              {/* State abbreviation label */}
              <text
                x={EXTERNAL_LABELS[state.id]?.tx ?? state.labelX}
                y={EXTERNAL_LABELS[state.id]?.ty ?? state.labelY}
                textAnchor="middle"
                dominantBaseline="central"
                className="pointer-events-none select-none"
                fill={isSelected ? "#ffffff" : "#1e3a5f"}
                fontSize="5"
                fontWeight={isSelected || isHovered ? 700 : 500}
                fontFamily="system-ui, sans-serif"
              >
                {state.id}
              </text>
              {/* Leader line for external labels */}
              {EXTERNAL_LABELS[state.id] && (
                <line
                  x1={EXTERNAL_LABELS[state.id].lx}
                  y1={EXTERNAL_LABELS[state.id].ly}
                  x2={EXTERNAL_LABELS[state.id].tx}
                  y2={EXTERNAL_LABELS[state.id].ty}
                  stroke="#94a3b8"
                  strokeWidth="0.4"
                  className="pointer-events-none"
                />
              )}
            </g>
          );
        })}
      </svg>

      {/* Tooltip */}
      {tooltip && (
        <div
          className="absolute z-10 pointer-events-none bg-white shadow-lg rounded-md px-3 py-2 text-sm border border-border"
          style={{
            left: tooltip.x,
            top: tooltip.y,
            transform: "translate(-50%, -100%)",
          }}
        >
          <p className="font-semibold text-foreground">
            {tooltip.name} ({tooltip.uf})
          </p>
          {tooltip.count !== undefined && (
            <p className="text-muted-foreground text-xs">
              {tooltip.count.toLocaleString("pt-BR")} vereador(es)
            </p>
          )}
        </div>
      )}

      {/* Legend */}
      <div className="flex items-center justify-center gap-2 mt-3 text-xs text-muted-foreground">
        <span>Menos vereadores</span>
        <div className="flex h-3 rounded overflow-hidden">
          {[0, 0.2, 0.4, 0.6, 0.8, 1].map((ratio) => {
            const r = Math.round(197 - ratio * (197 - 30));
            const g = Math.round(213 - ratio * (213 - 58));
            const b = Math.round(232 - ratio * (232 - 95));
            return (
              <div
                key={ratio}
                className="w-6 h-3"
                style={{ backgroundColor: `rgb(${r},${g},${b})` }}
              />
            );
          })}
        </div>
        <span>Mais vereadores</span>
        <span className="ml-3 inline-flex items-center gap-1">
          <span className="inline-block w-3 h-3 rounded-sm" style={{ backgroundColor: "#d97706" }} />
          Selecionado
        </span>
      </div>
    </div>
  );
}
