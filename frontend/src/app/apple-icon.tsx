import { ImageResponse } from "next/og";

// Ícone da tela inicial no iPhone: o mesmo desenho de icon.svg, em PNG 180×180.
// Sem cantos arredondados: o iOS aplica a máscara dele.
export const size = { width: 180, height: 180 };
export const contentType = "image/png";

export default function AppleIcon() {
  return new ImageResponse(
    (
      <div style={{ width: "100%", height: "100%", display: "flex", background: "#14213D" }}>
        <svg width="180" height="180" viewBox="0 0 180 180">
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
      </div>
    ),
    size,
  );
}
