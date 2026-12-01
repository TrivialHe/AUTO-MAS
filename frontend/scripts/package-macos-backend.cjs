// electron-builder runs afterPack before signing the .app.
const { execFileSync } = require('node:child_process')
const fs = require('node:fs')
const path = require('node:path')

module.exports = async function packageMacBackend(context) {
  if (context.electronPlatformName !== 'darwin') return
  if (process.platform !== 'darwin' || process.arch !== 'arm64') {
    throw new Error('Build the macOS backend on an Apple Silicon Mac with arm64 Node.js.')
  }

  const root = path.resolve(__dirname, '../..')
  const appName = context.packager.appInfo.productFilename + '.app'
  const contents = path.join(context.appOutDir, appName, 'Contents')
  const backend = path.join(contents, 'Resources', 'backend')
  const output = (file, args) => execFileSync(file, args, { cwd: root, encoding: 'utf8' }).trim()
  const uv = fs.realpathSync(output('/usr/bin/which', ['uv']))
  const python = fs.realpathSync(
    output(uv, ['python', 'find', '--system', '--managed-python', '--no-python-downloads', '3.12'])
  )
  const pythonRoot = path.dirname(path.dirname(python))
  for (const binary of [
    path.join(contents, 'MacOS', context.packager.appInfo.productFilename),
    uv,
    python,
  ])
    execFileSync('/usr/bin/lipo', ['-verify_arch', 'arm64', binary])

  const copyOptions = {
    recursive: true,
    verbatimSymlinks: true,
    filter: src =>
      !['__pycache__', '.DS_Store', '.git', 'build', 'dist'].includes(path.basename(src)) &&
      !src.endsWith('.egg-info') &&
      !src.endsWith('.pyc'),
  }
  fs.mkdirSync(path.join(backend, 'bin'), { recursive: true })
  fs.copyFileSync(uv, path.join(backend, 'bin', 'uv'))
  const licenses = path.join(contents, 'Resources', 'licenses')
  fs.mkdirSync(licenses, { recursive: true })
  fs.copyFileSync(path.join(root, 'LICENSE'), path.join(licenses, 'AGPL-3.0.txt'))
  fs.copyFileSync(path.join(root, 'docs/macos-distribution.md'), path.join(licenses, 'README.md'))
  fs.copyFileSync(
    path.join(root, 'frontend/node_modules/ant-design-vue/LICENSE'),
    path.join(licenses, 'ant-design-vue-MIT.txt')
  )
  for (const item of [
    'main.py',
    'app',
    'res',
    'interface.json',
    'pyproject.toml',
    'requirements.txt',
    'LICENSE',
    'plugins/auto_mas_core',
    'plugins/maa_cli_adapter',
    'plugins/maa_playcover_adapter',
  ]) {
    fs.cpSync(path.join(root, item), path.join(backend, item), copyOptions)
  }

  const embedded = path.join(backend, 'python')
  const site = path.join('lib', 'python3.12', 'site-packages')
  // System site-packages can contain unrelated packages installed by the builder.
  fs.cpSync(pythonRoot, embedded, {
    ...copyOptions,
    filter: src =>
      copyOptions.filter(src) &&
      src !== path.join(pythonRoot, site) &&
      !/^bin\/pip(?:3(?:\.12)?)?$/.test(path.relative(pythonRoot, src)),
  })
  execFileSync(path.join(embedded, 'bin', 'python3.12'), [
    '-IB',
    path.join(__dirname, 'relocate-macos-sysconfig.py'),
  ])
  const temporary = fs.mkdtempSync(path.join(backend, '.pack-'))
  try {
    const env = { ...process.env, UV_PROJECT_ENVIRONMENT: temporary }
    const run = args => execFileSync(uv, args, { cwd: root, env, stdio: 'inherit' })
    // uv then generates console scripts that find the adjacent python after the .app moves.
    run(['venv', '--relocatable', '--python', python, temporary])
    const bin = path.join(temporary, 'bin')
    const bootstrapScripts = new Set(fs.readdirSync(bin))
    const bootstrapSite = fs.readdirSync(path.join(temporary, site))
    run([
      'sync',
      '--locked',
      '--no-dev',
      '--no-install-project',
      '--link-mode',
      'copy',
      '--python',
      python,
    ])
    for (const name of bootstrapSite)
      fs.rmSync(path.join(temporary, site, name), { recursive: true })
    fs.renameSync(path.join(temporary, site), path.join(embedded, site))
    for (const name of fs.readdirSync(bin)) {
      if (!bootstrapScripts.has(name))
        fs.renameSync(path.join(bin, name), path.join(embedded, 'bin', name))
    }
  } finally {
    fs.rmSync(temporary, { recursive: true, force: true })
  }
}
