// FR : Redirige les appels API vers FastAPI sur la boucle locale.
// EN : Forwards API calls to FastAPI on loopback.
import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: "http://127.0.0.1:8000/:path*",
      },
    ];
  },
};

export default nextConfig;