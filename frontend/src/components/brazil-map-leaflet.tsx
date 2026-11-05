"use client";

import { useEffect, useState, useRef, useMemo, useCallback } from "react";
import { MapContainer, TileLayer, GeoJSON, useMap } from "react-leaflet";
import type { Layer, LeafletMouseEvent, PathOptions } from "leaflet";
import type { Feature, Geometry, FeatureCollection } from "geojson";
import "leaflet/dist/leaflet.css";

// ── Full state name → UF mapping ──────────────────────────────────────────
const STATE_NAME_TO_UF: Record<string, string> = {
  Acre: "AC",
  Alagoas: "AL",
  "Amapá": "AP",
  Amazonas: "AM",
  Bahia: "BA",
  "Ceará": "CE",
  "Distrito Federal": "DF",
  "Espírito Santo": "ES",
  "Goiás": "GO",
  "Maranhão": "MA",
  "Mato Grosso": "MT",
  "Mato Grosso do Sul": "MS",
  "Minas Gerais": "MG",
  "Pará": "PA",
  "Paraíba": "PB",
  "Paraná": "PR",
  Pernambuco: "PE",
  "Piauí": "PI",
  "Rio de Janeiro": "RJ",
  "Rio Grande do Norte": "RN",
  "Rio Grande do Sul": "RS",
  "Rondônia": "RO",
  Roraima: "RR",
  "Santa Catarina": "SC",
  "São Paulo": "SP",
  Sergipe: "SE",
  Tocantins: "TO",
};

// ── Props ─────────────────────────────────────────────────────────────────
export interface BrazilMapLeafletProps {
  selectedUf: string | null;
  onSelectUf: (uf: string) => void;
  stateData?: Record<string, number>;
}

// ── Color helper ──────────────────────────────────────────────────────────
function getColor(value: number | undefined, maxValue: number): string {
  if (value === undefined || maxValue === 0) return "#e8eef5";
  const ratio = Math.min(value / maxValue, 1);
  const r = Math.round(197 - ratio * (197 - 30));
  const g = Math.round(213 - ratio * (213 - 58));
  const b = Math.round(232 - ratio * (232 - 95));
  return `rgb(${r},${g},${b})`;
}

// ── Helper: resolve UF from a GeoJSON feature ────────────────────────────
function featureToUf(feature: Feature): string | null {
  const name: string | undefined =
    feature.properties?.name ?? feature.properties?.NAME ?? feature.properties?.nome;
  if (!name) return null;
  return STATE_NAME_TO_UF[name] ?? null;
}

// ── Sub-component that flies to a selected state ─────────────────────────
function FlyToState({
  geojson,
  selectedUf,
}: {
  geojson: FeatureCollection | null;
  selectedUf: string | null;
}) {
  const map = useMap();

  useEffect(() => {
    if (!selectedUf || !geojson) return;
    const feature = geojson.features.find((f) => featureToUf(f) === selectedUf);
    if (!feature) return;

    // Import L dynamically to avoid SSR issues
    import("leaflet").then((L) => {
      const layer = L.geoJSON(feature as never);
      const bounds = layer.getBounds();
      if (bounds.isValid()) {
        map.flyToBounds(bounds, { padding: [40, 40], maxZoom: 7, duration: 0.8 });
      }
    });
  }, [selectedUf, geojson, map]);

  return null;
}

// ── Enable scroll zoom on map focus ──────────────────────────────────────
function ScrollZoomOnFocus() {
  const map = useMap();

  useEffect(() => {
    map.scrollWheelZoom.disable();

    const enable = () => map.scrollWheelZoom.enable();
    const disable = () => map.scrollWheelZoom.disable();

    const container = map.getContainer();
    container.addEventListener("click", enable);
    container.addEventListener("mouseleave", disable);

    return () => {
      container.removeEventListener("click", enable);
      container.removeEventListener("mouseleave", disable);
    };
  }, [map]);

  return null;
}

// ── Main component ───────────────────────────────────────────────────────
export function BrazilMapLeaflet({
  selectedUf,
  onSelectUf,
  stateData,
}: BrazilMapLeafletProps) {
  const [geojson, setGeojson] = useState<FeatureCollection | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const geoJsonRef = useRef<L.GeoJSON | null>(null);

  // Fetch GeoJSON once
  useEffect(() => {
    setLoading(true);
    fetch(
      "https://raw.githubusercontent.com/codeforamerica/click_that_hood/master/public/data/brazil-states.geojson"
    )
      .then((res) => {
        if (!res.ok) throw new Error("Failed to fetch GeoJSON");
        return res.json();
      })
      .then((data: FeatureCollection) => {
        setGeojson(data);
        setError(false);
      })
      .catch(() => setError(true))
      .finally(() => setLoading(false));
  }, []);

  const maxValue = useMemo(() => {
    if (!stateData) return 0;
    return Math.max(...Object.values(stateData), 1);
  }, [stateData]);

  // Style callback — memoised on data that affects it
  const styleFn = useCallback(
    (feature: Feature<Geometry> | undefined): PathOptions => {
      if (!feature) return {};
      const uf = featureToUf(feature);
      const isSelected = uf === selectedUf;
      const count = uf ? stateData?.[uf] : undefined;
      return {
        fillColor: isSelected ? "#d97706" : getColor(count, maxValue),
        fillOpacity: isSelected ? 0.85 : 0.75,
        color: isSelected ? "#92400e" : "#ffffff",
        weight: isSelected ? 2.5 : 1,
      };
    },
    [selectedUf, stateData, maxValue]
  );

  // Event handler per feature
  const onEachFeature = useCallback(
    (feature: Feature<Geometry>, layer: Layer) => {
      const uf = featureToUf(feature);
      const name =
        feature.properties?.name ?? feature.properties?.NAME ?? feature.properties?.nome ?? "";
      const count = uf ? stateData?.[uf] : undefined;

      // Tooltip
      const tooltipContent = `<strong>${name} (${uf ?? "?"})</strong>${
        count !== undefined
          ? `<br/>${count.toLocaleString("pt-BR")} vereador(es)`
          : ""
      }`;
      layer.bindTooltip(tooltipContent, {
        sticky: true,
        direction: "top",
        className: "leaflet-state-tooltip",
      });

      // Hover highlight
      layer.on({
        mouseover: (e: LeafletMouseEvent) => {
          const target = e.target;
          target.setStyle({ weight: 2.5, color: "#1e3a5f", fillOpacity: 0.9 });
          target.bringToFront();
        },
        mouseout: (e: LeafletMouseEvent) => {
          // Reset to computed style
          geoJsonRef.current?.resetStyle(e.target);
        },
        click: () => {
          if (uf) onSelectUf(uf);
        },
      });
    },
    [stateData, onSelectUf]
  );

  // Force re-render of GeoJSON when selectedUf or stateData changes
  const geoJsonKey = useMemo(
    () => `${selectedUf ?? "none"}-${JSON.stringify(stateData ?? {})}`,
    [selectedUf, stateData]
  );

  // ── Render ──────────────────────────────────────────────────────────────
  if (error) {
    return (
      <div className="flex items-center justify-center h-[350px] md:h-[500px] rounded-xl border border-border bg-card text-muted-foreground text-sm">
        Falha ao carregar o mapa. Tente recarregar a pagina.
      </div>
    );
  }

  return (
    <div className="relative w-full">
      {/* Map container */}
      <div className="relative rounded-xl border border-border overflow-hidden h-[350px] md:h-[500px] bg-[#e8eef5]">
        {loading && (
          <div className="absolute inset-0 z-[1000] flex flex-col items-center justify-center bg-background/80 gap-3">
            <div className="h-8 w-8 rounded-full border-2 border-civic-blue border-t-transparent animate-spin" />
            <span className="text-sm text-muted-foreground">
              Carregando mapa...
            </span>
          </div>
        )}

        <MapContainer
          center={[-14.235, -51.925]}
          zoom={4}
          className="h-full w-full z-0"
          zoomControl={true}
          scrollWheelZoom={false}
          attributionControl={true}
          minZoom={3}
          maxZoom={10}
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />

          {geojson && (
            <GeoJSON
              key={geoJsonKey}
              ref={(ref) => {
                geoJsonRef.current = ref;
              }}
              data={geojson}
              style={styleFn}
              onEachFeature={onEachFeature}
            />
          )}

          <FlyToState geojson={geojson} selectedUf={selectedUf} />
          <ScrollZoomOnFocus />
        </MapContainer>
      </div>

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
          <span
            className="inline-block w-3 h-3 rounded-sm"
            style={{ backgroundColor: "#d97706" }}
          />
          Selecionado
        </span>
      </div>
    </div>
  );
}
