/** 应用数据根目录定位。 */
import * as path from 'path'
import { app } from 'electron'
import { getDeveloperBackendRepo, isDevelopmentEnvironment } from './instanceConfig'

export function getAppRoot(): string {
  const developerRepo = getDeveloperBackendRepo()
  if (developerRepo) return developerRepo
  if (!app) return process.cwd()
  if (process.platform === 'darwin' && app.isPackaged) return app.getPath('userData')
  return isDevelopmentEnvironment()
    ? path.dirname(app.getAppPath())
    : path.dirname(app.getPath('exe'))
}

/** Finder launches the bundle with a writable user-data directory and read-only code. */
export function getMacBackendPaths(dataRoot: string) {
  const bundled = app.isPackaged && !getDeveloperBackendRepo()
  const source = bundled ? path.join(process.resourcesPath, 'backend') : dataRoot
  const python = bundled
    ? path.join(source, 'python', 'bin', 'python3')
    : path.resolve(source, process.env.UV_PROJECT_ENVIRONMENT || '.venv', 'bin', 'python')
  return { bundled, source, python }
}
