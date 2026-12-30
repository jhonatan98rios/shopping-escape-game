import type { NextConfig } from 'next';
import path from 'node:path';

const config: NextConfig = {
  agentRules: false,
  experimental: { agentUpgrade: false },
  reactStrictMode: false, // one WebGL context, created once
  turbopack: { root: path.resolve(__dirname) },
};
export default config;
