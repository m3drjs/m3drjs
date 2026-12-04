/** @type {import('next').NextConfig} */
const BACKEND_URL = process.env.BACKEND_URL || "http://localhost:8000";

const nextConfig = {
  output: "standalone",
  reactStrictMode: true,
  // Allow the dev server to be accessed through preview proxies.
  allowedDevOrigins: ["*.e2b.app", "localhost", "127.0.0.1"],
  // The browser only ever calls relative /api/* URLs; Next proxies them to FastAPI.
  async rewrites() {
    return [
      { source: "/api/v1/:path*", destination: `${BACKEND_URL}/api/v1/:path*` },
      { source: "/health", destination: `${BACKEND_URL}/health` },
    ];
  },
  // Disable response compression so Server-Sent Events stream token-by-token.
  compress: false,
};

export default nextConfig;
