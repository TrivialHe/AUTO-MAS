// Run on Apple Silicon with the path to a built .app. No game account is needed.
import assert from 'node:assert/strict'
import { mkdir, mkdtemp, realpath, rm, writeFile } from 'node:fs/promises'
import { createServer } from 'node:net'
import { tmpdir } from 'node:os'
import path from 'node:path'
import { _electron, expect } from '@playwright/test'

const bundle = path.resolve(process.argv[2] ?? '../dist/mac-arm64/AUTO-MAS.app')
const executablePath = path.join(bundle, 'Contents/MacOS/AUTO-MAS')
const scratch = await mkdtemp(path.join(tmpdir(), 'automas-packaged-'))
const profile = path.join(scratch, '验收 profile')
const listener = createServer()
await new Promise((resolve, reject) => {
  listener.once('error', reject)
  listener.listen(0, '127.0.0.1', resolve)
})
const port = listener.address().port
await new Promise(resolve => listener.close(resolve))

const env = { ...process.env, AUTO_MAS_HTTP_PORT: String(port), AUTO_MAS_TELEMETRY: 'disabled' }
for (const key of ['ELECTRON_RUN_AS_NODE', 'AUTO_MAS_BACKEND_REPO', 'AUTO_MAS_RUNTIME_EXE'])
  delete env[key]

async function checkLifecycle(forceQuit) {
  const desktop = await _electron.launch({
    executablePath,
    env,
    args: [`--user-data-dir=${profile}`],
    timeout: 45_000,
  })
  const main = desktop.process()
  try {
    const data = await desktop.evaluate(({ app }) => app.getPath('userData'))
    assert.equal(await realpath(data), await realpath(profile))
    const window = await desktop.firstWindow()
    await expect(window.locator('.home-title')).toBeVisible({ timeout: 120_000 })
    const state = await window.evaluate(() => window.electronAPI.backendStatus())
    assert.ok(state.isRunning && Number.isInteger(state.pid))
    const healthUrl = `http://127.0.0.1:${port}/api/core/health`
    const health = await (await fetch(healthUrl)).json()
    assert.equal(health.businessStatus, 'ready')
    assert.equal(health.startupActivation, 'active')

    if (!forceQuit) {
      const systemLogin = await desktop.evaluate(({ app }) => app.getLoginItemSettings())
      const settings = await (
        await fetch(`http://127.0.0.1:${port}/api/setting/get`, { method: 'POST' })
      ).json()
      assert.equal(settings.code, 200)
      assert.equal(settings.macosLoginItemStatus, systemLogin.status)
      assert.equal(settings.data.Start.IfSelfStart, systemLogin.status === 'enabled')
      assert.equal(settings.scheduledWakeupSupported, false)
      await window.evaluate(() => {
        location.hash = '/queue'
      })
      await expect(window.locator('.queue-main')).toBeVisible()
    }
    const stopped = desktop.waitForEvent('close', { timeout: 45_000 })
    if (forceQuit) main.kill('SIGKILL')
    else
      await desktop.evaluate(({ app }) => {
        setTimeout(() => app.quit(), 0)
      })
    await stopped
    await expect
      .poll(() => {
        try {
          process.kill(state.pid, 0)
          return true
        } catch (error) {
          if (error.code === 'ESRCH') return false
          throw error
        }
      })
      .toBe(false)
    console.log(`${health.version}: ${forceQuit ? 'parent exit' : 'normal quit'} released backend`)
  } finally {
    if (main.exitCode === null && main.signalCode === null) main.kill('SIGKILL')
  }
}

try {
  await mkdir(path.join(profile, 'config'), { recursive: true })
  await writeFile(
    path.join(profile, 'config/frontend_config.json'),
    JSON.stringify({ Function: { IfEnableTelemetry: false } })
  )
  await checkLifecycle(false)
  await checkLifecycle(true)
} finally {
  await rm(scratch, { recursive: true, force: true })
}
