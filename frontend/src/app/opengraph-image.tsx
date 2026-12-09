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
          <svg width="88" height="88" viewBox="0 0 64 64">
            <rect width="64" height="64" rx="14" fill="#14213D" />
            <path d="M8 10h14v7h-7v30h7v7H8z M56 10H42v7h7v30h-7v7h14z" fill="#F6F5F1" />
            <g transform="rotate(-4 32 32)">
              <rect x="19" y="25" width="26" height="14" rx="2" fill="#FFD84D" />
              <rect x="23" y="30.5" width="18" height="3" rx="1.5" fill="#14213D" />
            </g>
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
