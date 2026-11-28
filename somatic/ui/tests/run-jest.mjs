import { mkdtemp, rm } from 'node:fs/promises'
import { existsSync } from 'node:fs'
import { createRequire } from 'node:module'
import { dirname, join, resolve } from 'node:path'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { build } from 'esbuild'

const uiRoot = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const require = createRequire(import.meta.url)
const packages = ['jest', 'jest-environment-jsdom', 'react', 'react-dom/client']
const missing = packages.filter((name) => {
  try { require.resolve(name); return false } catch { return true }
})
const jestBin = join(uiRoot, 'node_modules', '.bin', 'jest')
if (!existsSync(jestBin)) missing.push('node_modules/.bin/jest')
if (missing.length) {
  console.error(`Jest DOM tests cannot run; missing local dependencies: ${missing.join(', ')}`)
  process.exitCode = 1
} else {
  // Keep the generated test within the app and remove only this invocation's directory.
  const temp = await mkdtemp(join(uiRoot, 'tests', 'jest-run-'))
  try {
    const target = join(temp, 'signals.test.cjs')
    await build({ entryPoints: [join(uiRoot, 'tests', 'signals.jest.tsx')], bundle: true, packages: 'external', platform: 'node', format: 'cjs', outfile: target })
    const result = spawnSync(jestBin, [
      '--env=jsdom', '--runInBand', '--no-watchman', '--cacheDirectory', join(temp, 'cache'), '--runTestsByPath', target,
      '--config', JSON.stringify({ rootDir: uiRoot, testMatch: ['**/*.test.cjs'] }),
    ], { cwd: uiRoot, stdio: 'inherit', env: { ...process.env, TMPDIR: temp, TMP: temp, TEMP: temp } })
    if (result.error) throw result.error
    process.exitCode = result.status ?? 1
  } finally {
    await rm(temp, { recursive: true, force: true })
  }
}
