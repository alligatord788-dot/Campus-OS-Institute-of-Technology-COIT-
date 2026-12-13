import type { NextConfig } from "next";

// The browser only ever talks to this Next.js origin. /api/* is forwarded server-side to FastAPI,
// so cookies stay first-party and no backend URL or key is exposed to the client.
const backend = process.env.BACKEND_URL || "http://localhost:8000";

const config: NextConfig = {
  reactStrictMode: true,
  // Don't let `next dev` write AGENTS.md instructions into the project.
  agentRules: false,
  experimental: { agentUpgrade: false },
  poweredByHeader: false,
  // No floating dev badge over the UI (errors are still shown).
  devIndicators: false,
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${backend}/api/:path*` }];
  },
  async headers() {
    return [{
      source: "/:path*",
      headers: [
        { key: "X-Content-Type-Options", value: "nosniff" },
        { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
        { key: "X-Frame-Options", value: "DENY" },
        { key: "Permissions-Policy", value: "camera=(self), microphone=(self), geolocation=()" },
      ],
    }];
  },
};

export default config;
