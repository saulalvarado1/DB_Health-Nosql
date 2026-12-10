import '@testing-library/jest-dom/vitest'
import { cleanup } from '@testing-library/react'
import { afterEach, vi } from 'vitest'

import { clearAccessToken } from '../core/token-store'

afterEach(() => {
  cleanup()
  clearAccessToken()
  window.sessionStorage.clear()
  vi.restoreAllMocks()
})
