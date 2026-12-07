import esbuild from 'esbuild'

await esbuild.build({
  entryPoints: {
    index: 'src/App.tsx',
  },
  bundle: true,
  format: 'esm',
  target: 'es2020',
  jsx: 'automatic',
  outdir: 'dist',
  outExtension: { '.js': '.mjs' },
  loader: { '.css': 'text' },
  external: [
    '@kirocrew/app-sdk',
    '@kirocrew/app-sdk/*',
    'react',
    'react/*',
    'react-dom',
    'react-dom/*',
  ],
  logLevel: 'info',
})
