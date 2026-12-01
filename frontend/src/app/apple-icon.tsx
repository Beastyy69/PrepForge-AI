import { ImageResponse } from "next/og";

// iPhone/iPad "Add to Home Screen" icon (180x180 PNG), drawn from the same logo as src/app/icon.svg.
export const size = { width: 180, height: 180 };
export const contentType = "image/png";

const LOGO = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" fill="#1f3b73"/><path d="M21 15V50M21 15H31A9 9 0 0 1 31 33H21" fill="none" stroke="#ffffff" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/><path d="M36 50L50 36M43 36H50V43" fill="none" stroke="#f5b544" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></svg>`;

export default function AppleIcon() {
  return new ImageResponse(
    // iOS rounds the corners itself, so the tile is a full square here.
    // eslint-disable-next-line @next/next/no-img-element
    <img src={`data:image/svg+xml;base64,${Buffer.from(LOGO).toString("base64")}`} width={180} height={180} alt="" />,
    size,
  );
}
