import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, expect, it, vi } from 'vitest'

import { adminApi } from '../api/resources'
import { AuthContext } from '../auth/context'
import { AdminActivityPage } from './AdminActivityPage'

afterEach(() => vi.restoreAllMocks())

function renderAdmin() {
  const admin = { id: '1', email: 'admin@example.com', is_admin: true, is_active: true, created_at: '' }
  render(<MemoryRouter><AuthContext.Provider value={{ user: admin, isInitializing: false,
    login: vi.fn(), loginWithGoogle: vi.fn(), register: vi.fn(), logout: vi.fn() }}>
    <AdminActivityPage />
  </AuthContext.Provider></MemoryRouter>)
}

it('muestra las cuentas previas aunque todavía no tengan inicios registrados', async () => {
  vi.spyOn(adminApi, 'auditLogs').mockResolvedValue([])
  vi.spyOn(adminApi, 'accounts').mockResolvedValue([{
    id: 'member-id', email: 'anterior@example.com', created_at: '2026-11-01T10:00:00Z', last_login: null, login_count: 0,
  }])
  renderAdmin()
  await userEvent.click(screen.getByRole('button', { name: 'Cuentas y accesos' }))
  expect(await screen.findByRole('cell', { name: 'anterior@example.com' })).toBeVisible()
  expect(screen.getByRole('cell', { name: 'Sin registro' })).toBeVisible()
  expect(screen.getByRole('cell', { name: '0' })).toBeVisible()
  await userEvent.click(screen.getByRole('button', { name: 'anterior@example.com' }))
  expect(await screen.findByRole('heading', { name: 'Historial de anterior@example.com' })).toBeVisible()
  expect(adminApi.auditLogs).toHaveBeenLastCalledWith({ actorId: 'member-id', limit: 26, offset: 0 })
  await userEvent.click(screen.getByRole('button', { name: 'Volver a cuentas' }))
  expect(await screen.findByRole('button', { name: 'anterior@example.com' })).toBeVisible()
})

it('actualiza las visitas cuando cambia el período', async () => {
  vi.spyOn(adminApi, 'auditLogs').mockResolvedValue([])
  const summary = vi.spyOn(adminApi, 'summary').mockImplementation(async period => ({
    start: '', end: '', failed_logins: 0, users_logged_in: 1,
    pages: period === 'today' ? [] : [{ page: 'alerts', visits: 3 }],
  }))
  renderAdmin()
  await userEvent.click(screen.getByRole('button', { name: 'Resumen de uso' }))
  expect(await screen.findByRole('cell', { name: 'Alertas' })).toBeVisible()
  await userEvent.selectOptions(screen.getByLabelText('Período'), 'today')
  expect(await screen.findByText('No hay visitas registradas en este período.')).toBeVisible()
  expect(summary).toHaveBeenLastCalledWith('today')
})

it('permite filtrar por resultado y consultar los detalles de un evento', async () => {
  const auditLogs = vi.spyOn(adminApi, 'auditLogs').mockResolvedValue([{
    id: 'event-1', actor_user_id: null, actor_email: null, action: 'auth.login', result: 'failure',
    resource_id: null, resource_type: 'auth', channel: 'web', browser: 'Firefox', device: 'Móvil',
    client_ip: '192.0.2.1', created_at: '2026-12-10T13:00:00Z', details: { intento: 1 },
  }])
  renderAdmin()
  expect(await screen.findByText('Firefox · Móvil')).toBeVisible()
  await userEvent.click(screen.getByText('Detalles', { selector: 'summary' }))
  expect(screen.getByText('intento: 1')).toBeVisible()
  await userEvent.click(screen.getByText('Filtros', { selector: 'summary' }))
  await userEvent.selectOptions(screen.getByLabelText('Resultado'), 'failure')
  await userEvent.click(screen.getByRole('button', { name: 'Aplicar filtros' }))
  expect(auditLogs).toHaveBeenLastCalledWith(expect.objectContaining({ result: 'failure' }))
  expect(await screen.findByText(/1 activo/)).toBeVisible()
})

it('muestra la actividad previa reconstruida y filtra por usuario', async () => {
  vi.spyOn(adminApi, 'auditLogs').mockResolvedValue([])
  const legacy = vi.spyOn(adminApi, 'legacyActivity').mockResolvedValue({
    audit_started_at: '2026-12-05T12:00:00Z',
    accounts: [{
      id: 'member-id', email: 'anterior@example.com', created_at: '2026-11-01T10:00:00Z', databases_added: 2,
      first_database_at: '2026-11-02T10:00:00Z', last_database_at: '2026-11-04T10:00:00Z',
      samples_collected: 120, last_sample_at: '2026-12-04T10:00:00Z', alerts_opened: 3,
    }],
    events: [{
      kind: 'database.added', occurred_at: '2026-11-04T10:00:00Z', actor_user_id: 'member-id',
      actor_email: 'anterior@example.com', resource_name: 'ventas', engine_id: 'mongodb', detail: null,
    }],
  })
  renderAdmin()
  await userEvent.click(screen.getByRole('button', { name: 'Actividad previa' }))
  expect(await screen.findByText('Actividad reconstruida, no auditada.')).toBeVisible()
  expect(screen.getByRole('cell', { name: 'Instancia agregada' })).toBeVisible()
  expect(screen.getByRole('cell', { name: 'ventas · MongoDB' })).toBeVisible()
  expect(screen.getByRole('cell', { name: '120' })).toBeVisible()
  expect(legacy).toHaveBeenLastCalledWith({ limit: 26, offset: 0, actorEmail: '' })

  await userEvent.type(screen.getByLabelText('Usuario'), 'anterior')
  await userEvent.click(screen.getByRole('button', { name: 'Aplicar filtro' }))
  expect(legacy).toHaveBeenLastCalledWith({ limit: 26, offset: 0, actorEmail: 'anterior' })
})
