import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { build } from 'esbuild'

const __dirname = dirname(fileURLToPath(import.meta.url))

await build({
  entryPoints: [resolve(__dirname, 'src/App.tsx')],
  bundle: true,
  format: 'esm',
  target: 'es2020',
  jsx: 'automatic',
  outfile: resolve(__dirname, 'dist/index.mjs'),
  external: [
    '@kirocrew/app-sdk',
    '@kirocrew/app-sdk/*',
    'react',
    'react/*',
    'lucide-react',
  ],
  sourcemap: false,
})
