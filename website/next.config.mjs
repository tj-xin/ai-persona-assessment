/** @type {import('next').NextConfig} */
const nextConfig = {
  turbopack: { root: import.meta.dirname },
  allowedDevOrigins: ['127.0.0.1'],
};

export default nextConfig;
