import { build } from 'esbuild'

await build({
  entryPoints: ['src/App.tsx'],
  bundle: true,
  format: 'esm',
  target: 'es2020',
  // App Kit provides React as a module, not a browser-global `React` object.
  // Use the automatic JSX runtime so every compiled component imports it.
  jsx: 'automatic',
  outfile: 'dist/index.mjs',
  external: [
    '@kirocrew/app-sdk',
    '@kirocrew/app-sdk/*',
    'react',
    'react/*',
    'lucide-react',
  ],
  sourcemap: false,
})
