import esbuild from 'esbuild'

await esbuild.build({
  entryPoints: {
    index: 'src/App.tsx',
    'session-control': 'src/SessionControl.tsx',
  },
  bundle: true,
  format: 'esm',
  target: 'es2020',
  jsx: 'automatic',
  outdir: 'dist',
  outExtension: { '.js': '.mjs' },
  external: [
    '@kirocrew/app-sdk',
    '@kirocrew/app-sdk/*',
    'react',
    'react/*',
  ],
  logLevel: 'info',
})
