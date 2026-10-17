import { defineConfig } from '@playwright/test'

// CHROMIUM_PATH lets a machine with a pre-installed Chromium skip `playwright install`.
const executablePath = process.env.CHROMIUM_PATH || undefined

export default defineConfig({
  testDir: './e2e',
  use: { baseURL: 'http://localhost:4173', launchOptions: { executablePath } },
  webServer: {
    command: 'npm run build && npm run preview',
    url: 'http://localhost:4173',
    reuseExistingServer: true,
    timeout: 120_000,
  },
})
