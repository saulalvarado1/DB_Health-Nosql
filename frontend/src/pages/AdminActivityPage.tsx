import { useEffect, useState } from 'react'
import { Navigate } from 'react-router-dom'

import { useAuth } from '../auth/useAuth'
import type { AccountActivity, AuditLog, LegacyAccount, LegacyActivity, UsagePeriod, UsageSummary } from '../api/contracts'
import { adminApi } from '../api/resources'
import { Button, ErrorNotice, LoadingState, PageHeading, Panel } from '../components/ui'
import { getErrorMessage } from '../core/errors'
import { formatDateWithSeconds } from '../core/format'

const actionLabels: Record<string, string> = {
  'page.view': 'Pantalla visitada', 'database.export': 'Exportación de reporte',
  'database.list': 'Consulta de instancias', 'database.read': 'Consulta de instancia',
  'database.history': 'Consulta de historial', 'threshold.read': 'Consulta de umbrales',
  'alert.list': 'Consulta de alertas', 'telegram.command': 'Comando de Telegram',
  'admin.accounts': 'Consulta de cuentas', 'admin.events': 'Consulta de bitácora',
  'auth.register': 'Registro de usuario',
  'auth.login': 'Inicio de sesión',
  'auth.google_login': 'Inicio con Google',
  'database.test_connection': 'Prueba de conexión',
  'database.create': 'Creación de instancia',
  'database.update': 'Actualización de instancia',
  'database.delete': 'Eliminación de instancia',
  'database.collect': 'Recolección manual',
  'threshold.update': 'Actualización de umbral',
  'alert.acknowledge': 'Alerta reconocida',
  'telegram.test': 'Prueba de Telegram',
  'github.issue_test': 'Prueba de GitHub Issue',
  'admin.legacy': 'Consulta de actividad previa',
}

function readableAction(action: string): string {
  return actionLabels[action] ?? action
}

function detailsText(entry: AuditLog): string {
  if (!entry.details) return '—'
  return Object.entries(entry.details)
    .map(([key, value]) => `${key}: ${typeof value === 'object' ? JSON.stringify(value) : String(value)}`)
    .join(' · ')
}

const channels: Record<string, string> = { web: 'Web', api: 'API', vscode: 'VS Code', telegram: 'Telegram' }
const results: Record<string, string> = { success: 'Correcto', failure: 'Fallido', received: 'Recibido' }
const pages: Record<string, string> = { dashboard: 'Dashboard', databases: 'Bases de datos', database_create: 'Nueva instancia',
  database_detail: 'Detalle de instancia', thresholds: 'Configuración', alerts: 'Alertas', docs: 'Documentación', admin_activity: 'Actividad global' }
const pageSize = 25
const initialFilters = { action: '', actorEmail: '', channel: '', result: '' }

type ActivityView = 'events' | 'accounts' | 'summary' | 'legacy'
type AccountHistory = { id: string; email: string; returnOffset: number }

function UsageMetrics({ summary }: { summary: UsageSummary }) {
  const totalVisits = summary.pages.reduce((count, page) => count + page.visits, 0)
  return <>
    <section className="metric-grid" aria-label="Uso registrado">
      <article className="metric-card"><span>Usuarios que iniciaron sesión</span><strong>{summary.users_logged_in}</strong><small>Cuentas distintas</small></article>
      <article className="metric-card"><span>Intentos fallidos de acceso</span><strong>{summary.failed_logins}</strong></article>
      <article className="metric-card"><span>Visitas a pantallas</span><strong>{totalVisits}</strong></article>
    </section>
    <Panel title="Pantallas más visitadas" description="Visitas registradas al abrir una pantalla, ordenadas de mayor a menor.">
      {summary.pages.length ? <div className="table-wrap"><table>
        <thead><tr><th>Pantalla</th><th>Visitas</th></tr></thead>
        <tbody>{summary.pages.map(row => <tr key={row.page}>
          <td>{pages[row.page] ?? row.page}</td><td>{row.visits}</td>
        </tr>)}</tbody>
      </table></div> : <p>No hay visitas registradas en este período.</p>}
    </Panel>
  </>
}

const legacyKinds: Record<string, string> = {
  'account.registered': 'Registro de cuenta', 'database.added': 'Instancia agregada', 'alert.opened': 'Alerta generada',
}
const engines: Record<string, string> = { mongodb: 'MongoDB', redis: 'Redis' }
const severities: Record<string, string> = { critical: 'Crítica', warning: 'Advertencia' }

function optionalDate(value: string | null): string {
  return value ? formatDateWithSeconds(value) : '—'
}

type LegacyResult = { key: string; data?: LegacyActivity; error?: string }

function LegacyActivityView({ revision }: { revision: number }) {
  const [draft, setDraft] = useState('')
  const [email, setEmail] = useState('')
  const [offset, setOffset] = useState(0)
  const [accounts, setAccounts] = useState<LegacyAccount[]>([])
  const [result, setResult] = useState<LegacyResult | null>(null)
  const key = `${revision}|${email}|${offset}`

  useEffect(() => {
    let active = true
    adminApi.legacyActivity({ limit: pageSize + 1, offset, actorEmail: email })
      .then(data => {
        if (!active) return
        setResult({ key, data })
        if (offset === 0) setAccounts(data.accounts)
      })
      .catch((reason: unknown) => { if (active) setResult({ key, error: getErrorMessage(reason) }) })
    return () => { active = false }
  }, [key, offset, email])

  const loading = result?.key !== key
  const events = result?.data?.events ?? []
  const auditStart = result?.data?.audit_started_at ?? null
  const visibleAccounts = accounts.filter(account => account.email.includes(email.toLowerCase()))
  const totals = visibleAccounts.reduce((sum, account) => ({
    databases: sum.databases + account.databases_added,
    samples: sum.samples + account.samples_collected,
    alerts: sum.alerts + account.alerts_opened,
  }), { databases: 0, samples: 0, alerts: 0 })

  if (result?.error && !loading) return <ErrorNotice message={result.error} />
  if (loading && !result?.data) return <LoadingState label="Reconstruyendo actividad previa…" />

  return <>
    <div className="notice notice--info" role="note">
      <strong>Actividad reconstruida, no auditada.</strong>{' '}
      {auditStart
        ? `La bitácora empezó a registrar el ${formatDateWithSeconds(auditStart)}. Aquí se muestra lo anterior a esa fecha`
        : 'La bitácora aún no tiene eventos, así que se muestra toda la actividad conocida'}
      , deducido de las fechas de registro de cuentas, instancias, muestras y alertas. No hay inicios de sesión,
      IP, navegador ni pantallas visitadas de ese período, y las instancias que se eliminaron no aparecen.
    </div>
    <section className="metric-grid" aria-label="Actividad previa">
      <article className="metric-card"><span>Cuentas anteriores</span><strong>{visibleAccounts.length}</strong></article>
      <article className="metric-card"><span>Instancias agregadas</span><strong>{totals.databases}</strong></article>
      <article className="metric-card"><span>Muestras recolectadas</span><strong>{totals.samples}</strong><small>Por el monitoreo automático</small></article>
      <article className="metric-card"><span>Alertas generadas</span><strong>{totals.alerts}</strong></article>
    </section>
    <Panel title="Cuentas anteriores a la bitácora" description="Uso de cada cuenta deducido de sus instancias y del monitoreo que generaron.">
      {visibleAccounts.length ? <div className="table-wrap"><table>
        <thead><tr><th>Usuario</th><th>Fecha de registro</th><th>Instancias agregadas</th><th>Última instancia agregada</th>
          <th>Muestras</th><th>Última muestra</th><th>Alertas</th></tr></thead>
        <tbody>{visibleAccounts.map(account => <tr key={account.id}>
          <td>{account.email}</td><td>{formatDateWithSeconds(account.created_at)}</td>
          <td>{account.databases_added}</td><td>{optionalDate(account.last_database_at)}</td>
          <td>{account.samples_collected}</td><td>{optionalDate(account.last_sample_at)}</td>
          <td>{account.alerts_opened}</td>
        </tr>)}</tbody>
      </table></div> : <p>No hay cuentas creadas antes de la bitácora.</p>}
    </Panel>
    <Panel title="Línea de tiempo reconstruida" description="Eventos deducidos, del más reciente al más antiguo.">
      <form className="admin-filters" onSubmit={event => {
        event.preventDefault()
        setOffset(0)
        setEmail(draft.trim())
      }}>
        <label className="field"><span>Usuario</span><input value={draft} placeholder="Correo del usuario"
          onChange={event => setDraft(event.target.value)} /></label>
        <Button variant="secondary" type="submit">Aplicar filtro</Button>
      </form>
      {loading ? <LoadingState label="Cargando eventos…" /> : events.length === 0
        ? <div className="empty-state"><h3>Sin registros</h3><p>No hay actividad previa que coincida con el filtro.</p></div>
        : <div className="table-wrap"><table className="responsive-table audit-table"><thead><tr>
          <th>Fecha</th><th>Usuario</th><th>Evento</th><th>Detalle</th>
        </tr></thead><tbody>{events.slice(0, pageSize).map((entry, index) => <tr key={`${offset + index}-${entry.kind}-${entry.occurred_at}`}>
          <td data-label="Fecha">{formatDateWithSeconds(entry.occurred_at)}</td>
          <td data-label="Usuario">{entry.actor_email}</td>
          <td data-label="Evento"><strong>{legacyKinds[entry.kind] ?? entry.kind}</strong></td>
          <td data-label="Detalle">{[entry.resource_name, entry.engine_id ? engines[entry.engine_id] ?? entry.engine_id : null,
            entry.detail ? severities[entry.detail] ?? entry.detail : null].filter(Boolean).join(' · ') || '—'}</td>
        </tr>)}</tbody></table></div>}
      <div className="pagination">
        <Button variant="secondary" disabled={loading || offset === 0}
          onClick={() => setOffset(offset - pageSize)}>Anterior</Button>
        <span>Página {1 + offset / pageSize}</span>
        <Button variant="secondary" disabled={loading || events.length <= pageSize}
          onClick={() => setOffset(offset + pageSize)}>Siguiente</Button>
      </div>
    </Panel>
  </>
}

export function AdminActivityPage() {
  const { user } = useAuth()
  const [view, setView] = useState<ActivityView>('events')
  const [history, setHistory] = useState<AccountHistory | null>(null)
  const [period, setPeriod] = useState<UsagePeriod>('7d')
  const [summary, setSummary] = useState<UsageSummary | null>(null)
  const [entries, setEntries] = useState<AuditLog[]>([])
  const [accounts, setAccounts] = useState<AccountActivity[]>([])
  const [draft, setDraft] = useState(initialFilters)
  const [filters, setFilters] = useState(initialFilters)
  const [offset, setOffset] = useState(0)
  const [revision, setRevision] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!user?.is_admin) return
    let active = true
    const params = { ...filters, limit: pageSize + 1, offset }
    async function load() {
      if (view === 'legacy' && !history) return
      if (history || view === 'events') {
        const data = await adminApi.auditLogs(history
          ? { actorId: history.id, limit: pageSize + 1, offset }
          : params)
        if (active) setEntries(data)
      } else if (view === 'summary') {
        const data = await adminApi.summary(period)
        if (active) setSummary(data)
      } else {
        const data = await adminApi.accounts(params)
        if (active) setAccounts(data)
      }
    }
    load().catch((reason: unknown) => { if (active) setError(getErrorMessage(reason)) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [user?.is_admin, view, filters, offset, revision, period, history])

  if (!user?.is_admin) return <Navigate to="/" replace />

  function refresh() {
    setLoading(true)
    setError('')
    setRevision(value => value + 1)
  }

  function openHistory(id: string, email: string) {
    setHistory({ id, email, returnOffset: offset })
    setOffset(0)
    refresh()
  }

  function changeView(next: ActivityView) {
    setHistory(null)
    setView(next)
    setOffset(0)
    refresh()
  }

  const count = history || view === 'events' ? entries.length : accounts.length
  const activeFilterCount = view === 'accounts' ? Number(Boolean(filters.actorEmail)) : Object.values(filters).filter(Boolean).length
  return (
    <div className="page admin-page">
      <PageHeading eyebrow="Administración" title="Actividad global"
        description="Bitácora de accesos y uso de DB Health Monitor."
        action={<Button variant="secondary" onClick={refresh}>Actualizar</Button>} />
      <div className="activity-views" role="group" aria-label="Vista de actividad">
        <Button variant={view === 'events' ? 'primary' : 'secondary'} aria-pressed={view === 'events'}
          onClick={() => changeView('events')}>Bitácora</Button>
        <Button variant={view === 'accounts' ? 'primary' : 'secondary'} aria-pressed={view === 'accounts'}
          onClick={() => changeView('accounts')}>Cuentas y accesos</Button>
        <Button variant={view === 'summary' ? 'primary' : 'secondary'} aria-pressed={view === 'summary'}
          onClick={() => changeView('summary')}>Resumen de uso</Button>
        <Button variant={view === 'legacy' ? 'primary' : 'secondary'} aria-pressed={view === 'legacy'}
          onClick={() => changeView('legacy')}>Actividad previa</Button>
      </div>
      {view === 'legacy' ? <LegacyActivityView revision={revision} /> : view === 'summary' ? <>
        <Panel title="Resumen de uso" description="Días calendario en hora de Perú, incluido hoy.">
          <label className="field"><span>Período</span><select value={period} onChange={event => {
            setPeriod(event.target.value as UsagePeriod)
            refresh()
          }}>
            <option value="today">Hoy</option><option value="7d">Últimos 7 días</option>
            <option value="30d">Últimos 30 días</option>
          </select></label>
        </Panel>
        {error ? <ErrorNotice message={error} /> : loading ? <LoadingState /> : summary && <UsageMetrics summary={summary} />}
      </> : <>
      {history ? <Button variant="secondary" onClick={() => {
        setOffset(history.returnOffset)
        setHistory(null)
        refresh()
      }}>{view === 'accounts' ? 'Volver a cuentas' : 'Volver a la bitácora'}</Button> : <details className="activity-filter-panel">
        <summary>Filtros{activeFilterCount > 0 && <span> · {activeFilterCount} {activeFilterCount === 1 ? 'activo' : 'activos'}</span>}</summary>
        <form className="admin-filters" onSubmit={event => {
          event.preventDefault()
          setOffset(0)
          setFilters({ ...draft, actorEmail: draft.actorEmail.trim() })
          refresh()
        }}>
          <label className="field"><span>Usuario</span><input value={draft.actorEmail} placeholder="Correo del usuario"
            onChange={e => setDraft({ ...draft, actorEmail: e.target.value })} /></label>
          {view === 'events' && ([
            ['action', 'Acción', actionLabels], ['channel', 'Canal', channels], ['result', 'Resultado', results],
          ] as const).map(([key, label, options]) => (
            <label className="field" key={key}><span>{label}</span>
              <select value={draft[key]} onChange={e => setDraft({ ...draft, [key]: e.target.value })}>
                <option value="">Todos</option>
                {Object.entries(options).map(([value, text]) => <option key={value} value={value}>{text}</option>)}
              </select>
            </label>
          ))}
          <Button variant="secondary" type="submit">Aplicar filtros</Button>
        </form>
      </details>}
      <Panel title={history ? 'Historial de ' + history.email : view === 'events' ? 'Eventos' : 'Cuentas y accesos'}
        description={history ? 'Actividad de esta cuenta, de la más reciente a la más antigua.' : view === 'events'
          ? 'La IP es la que observa la API y puede pertenecer a un proxy. El navegador y el dispositivo se estiman a partir del cliente.'
          : 'El conteo incluye los inicios de sesión registrados por la bitácora. Las cuentas anteriores conservan su fecha de registro.'}>
        {error ? <ErrorNotice message={error} /> : loading ? <LoadingState label="Cargando actividad…" />
          : count === 0 ? <div className="empty-state"><h3>Sin registros</h3>
              <p>{history ? 'Todavía no hay acciones registradas para esta cuenta.' : 'Los registros que coincidan con tus filtros aparecerán aquí.'}</p></div> : !history && view === 'accounts' ? (
          <div className="table-wrap"><table><thead><tr>
            <th>Usuario</th><th>Fecha de registro</th><th>Último inicio registrado</th><th>Inicios registrados</th>
          </tr></thead><tbody>{accounts.slice(0, pageSize).map(account => <tr key={account.email}>
            <td><button className="text-action" onClick={() => openHistory(account.id, account.email)}>{account.email}</button></td><td>{formatDateWithSeconds(account.created_at)}</td>
            <td>{account.last_login ? formatDateWithSeconds(account.last_login) : 'Sin registro'}</td><td>{account.login_count}</td>
          </tr>)}</tbody></table></div>
        ) : (
          <div className="table-wrap"><table className="responsive-table audit-table"><thead><tr>
            <th>Fecha</th><th>Usuario</th><th>Acción</th><th>Origen</th><th>Resultado</th>
          </tr></thead><tbody>{entries.slice(0, pageSize).map(entry => <tr key={entry.id}>
            <td data-label="Fecha">{formatDateWithSeconds(entry.created_at)}</td>
            <td data-label="Usuario">{!history && entry.actor_user_id && entry.actor_email
              ? <button className="text-action" onClick={() => openHistory(entry.actor_user_id!, entry.actor_email!)}>{entry.actor_email}</button>
              : entry.actor_email ?? 'Sin usuario verificado'}</td>
            <td data-label="Acción"><div><strong>{readableAction(entry.action)}</strong>
              {entry.resource_id && <small className="audit-meta">{entry.action === 'page.view'
                ? pages[entry.resource_id] ?? entry.resource_id : entry.resource_id}</small>}
              {entry.details && Object.keys(entry.details).length > 0 && <details className="audit-details">
                <summary>Detalles</summary><small>{detailsText(entry)}</small></details>}
            </div></td>
            <td data-label="Origen"><div>{channels[entry.channel ?? ''] ?? 'Sin registro'}
              <small className="audit-meta mono">{entry.client_ip ?? 'IP sin registro'}</small>
              <small className="audit-meta">{[entry.browser, entry.device].filter(Boolean).join(' · ')}</small>
            </div></td>
            <td data-label="Resultado"><span className={'audit-result audit-result--' + (entry.result ?? 'unknown')}>{results[entry.result ?? ''] ?? 'Sin registro'}</span></td>
          </tr>)}</tbody></table></div>
        )}
        <div className="pagination">
          <Button variant="secondary" disabled={loading || offset === 0}
            onClick={() => { setOffset(offset - pageSize); refresh() }}>Anterior</Button>
          <span>Página {1 + offset / pageSize}</span>
          <Button variant="secondary" disabled={loading || !!error || count <= pageSize}
            onClick={() => { setOffset(offset + pageSize); refresh() }}>Siguiente</Button>
        </div>
      </Panel>
      </>}
    </div>
  )
}
