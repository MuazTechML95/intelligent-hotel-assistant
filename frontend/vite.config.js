import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Bind to 127.0.0.1 explicitly: on Windows 'localhost' can resolve to IPv6
// (::1) while the server listens on IPv4, which breaks the page load.
export default defineConfig({
  plugins: [react()],
  server: {
    host: '127.0.0.1',
    port: 5173,
  },
});
