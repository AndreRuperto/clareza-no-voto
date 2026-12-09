import { ImageResponse } from "next/og";

// Ícone da tela inicial no iPhone: o símbolo grande (docs/marca/simbolo.svg), em PNG 180×180.
// Sem cantos arredondados: o iOS aplica a máscara dele.
export const size = { width: 180, height: 180 };
export const contentType = "image/png";

export default function AppleIcon() {
  return new ImageResponse(
    (
      <div style={{ width: "100%", height: "100%", display: "flex", background: "#14213D" }}>
        <svg width="180" height="180" viewBox="0 0 64 64">
          <path d="M8 10h14v7h-7v30h7v7H8z M56 10H42v7h7v30h-7v7h14z" fill="#F6F5F1" />
          <g transform="rotate(-4 32 32)">
            <rect x="19" y="25" width="26" height="14" rx="2" fill="#FFD84D" />
            <rect x="23" y="30.5" width="18" height="3" rx="1.5" fill="#14213D" />
          </g>
        </svg>
      </div>
    ),
    size,
  );
}
