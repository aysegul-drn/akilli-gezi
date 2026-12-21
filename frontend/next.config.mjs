/** @type {import('next').NextConfig} */
const nextConfig = {
  // Multi-stage Docker imajı için küçük, bağımsız çalışma paketi üretir.
  output: 'standalone',
  reactStrictMode: true,
  poweredByHeader: false,
};

export default nextConfig;
