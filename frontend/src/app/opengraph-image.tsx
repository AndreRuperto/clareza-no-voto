import { ImageResponse } from "next/og";

// Imagem que aparece ao compartilhar o link (WhatsApp, redes): marca e frase-assinatura da prancha
export const alt = "Clareza no Voto: confira o que fizeram com o seu voto.";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function OpenGraphImage() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          padding: "72px 80px",
          background: "#F6F5F1",
          color: "#14213D",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 24 }}>
          <svg width="88" height="88" viewBox="0 0 180 180">
            <rect width="180" height="180" rx="40" fill="#14213D" />
            <rect x="30" y="76" width="120" height="34" rx="4" fill="#FFD84D" transform="rotate(-4 90 93)" />
            <path
              d="M56 92 L80 116 L126 64"
              fill="none"
              stroke="#FFFFFF"
              strokeWidth="18"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
          <span style={{ fontSize: 48, fontWeight: 800, letterSpacing: -1 }}>Clareza no Voto</span>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 28 }}>
          <div style={{ display: "flex", flexWrap: "wrap", fontSize: 76, fontWeight: 800, lineHeight: 1.05, letterSpacing: -2 }}>
            <span>Confira o que fizeram com o&nbsp;</span>
            <span style={{ display: "flex", position: "relative" }}>
              <span
                style={{
                  position: "absolute",
                  left: -6,
                  right: -8,
                  bottom: 6,
                  height: 36,
                  background: "#FFD84D",
                  borderRadius: 3,
                }}
              />
              <span style={{ position: "relative" }}>seu voto.</span>
            </span>
          </div>
          <span style={{ fontSize: 30, color: "#4A5468" }}>
            Gastos, presença, votos, emendas e processos de deputados e senadores, direto das fontes oficiais.
          </span>
        </div>
      </div>
    ),
    size,
  );
}
