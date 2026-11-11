import esbuild from 'esbuild'
import fs from 'node:fs'

const app = JSON.parse(fs.readFileSync(new URL('../app.json', import.meta.url)))
fs.mkdirSync('src', { recursive: true })
fs.writeFileSync(
  'src/generated.ts',
  `export const AGENTS: string[] = ${JSON.stringify(app.agents || [])}\n` +
  `export const SKILLS: string[] = ${JSON.stringify(app.skills || [])}\n`,
)

await esbuild.build({
  entryPoints: { index: 'src/App.tsx' },
  bundle: true,
  format: 'esm',
  target: 'es2020',
  jsx: 'automatic',
  outdir: 'dist',
  outExtension: { '.js': '.mjs' },
  external: ['@kirocrew/app-sdk', '@kirocrew/app-sdk/*', 'react', 'react/*', 'react-dom', 'react-dom/*', 'lucide-react'],
  logLevel: 'info',
})
