import type { NextConfig } from 'next'

const nextConfig: NextConfig = {
  allowedDevOrigins: [
    "localhost",
    "127.0.0.1",
    "*.local",
    "*.github.dev",
    "*.app.github.dev",
  ],
}

export default nextConfig