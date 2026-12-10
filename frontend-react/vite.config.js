import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/profile': 'http://localhost:8000',
      '/companies': 'http://localhost:8000',
      '/run': 'http://localhost:8000',
      '/compare': 'http://localhost:8000',
      '/runs': 'http://localhost:8000',
      '/events': 'http://localhost:8000',
      '/market': 'http://localhost:8000',
    },
  },
});
