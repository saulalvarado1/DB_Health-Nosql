import { useEffect, useRef, useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'

import { authApi } from '../api/resources'
import { useAuth } from '../auth/useAuth'
import { readAccessToken } from '../core/token-store'
import { Button } from './ui'

const navigation = [
  { to: '/', label: 'Dashboard', glyph: '▦' },
  { to: '/databases', label: 'Bases de datos', glyph: '◆' },
  { to: '/thresholds', label: 'Configuración', glyph: '⚙' },
  { to: '/alerts', label: 'Alertas', glyph: '!' },
]

const adminNavigation = { to: '/admin/activity', label: 'Actividad global', glyph: '☷' }

const pages: Record<string, string> = {
  '/': 'dashboard', '/databases': 'databases', '/databases/new': 'database_create',
  '/thresholds': 'thresholds', '/alerts': 'alerts', '/docs': 'docs', '/admin/activity': 'admin_activity',
}

export function AppShell() {
  const { user, logout } = useAuth()
  const { pathname } = useLocation()
  const previousVisit = useRef('')
  useEffect(() => {
    const path = pathname.replace(/\/$/, '') || '/'
    const page = pages[path] ?? (/^\/databases\/[^/]+$/.test(path) ? 'database_detail' : undefined)
    const visit = user?.id + '|' + path
    if (!user || !page || (page === 'admin_activity' && !user.is_admin) || previousVisit.current === visit) return
    previousVisit.current = visit
    void authApi.visit(page).catch(() => {})
  }, [pathname, user])

  const tokenDialog = useRef<HTMLDialogElement>(null)
  const accountMenu = useRef<HTMLDetailsElement>(null)
  const [activeToken, setActiveToken] = useState('')
  const [copyStatus, setCopyStatus] = useState('')

  function openToken() {
    setCopyStatus('')
    setActiveToken(readAccessToken() ?? '')
    tokenDialog.current?.showModal()
  }

  async function copyToken() {
    try {
      await navigator.clipboard.writeText(activeToken)
      setCopyStatus('Token copiado')
    } catch {
      setCopyStatus('Selecciona el token y cópialo manualmente.')
    }
  }

  return (
    <div className="app-shell">
      <a className="skip-link" href="#contenido">Saltar al contenido</a>
      <aside className="sidebar">
        <NavLink to="/" className="brand" aria-label="DB Health Monitor, inicio">
          <img src="/logo.svg" alt="" width="42" height="42" />
          <span>
            <strong>DB Health</strong>
            <small>Monitor V1.0</small>
          </span>
        </NavLink>

        <nav className="sidebar__nav" aria-label="Navegación principal">
          {navigation.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === '/'}
              className={({ isActive }) => `nav-item${isActive ? ' nav-item--active' : ''}`}
            >
              <span className="nav-item__glyph" aria-hidden="true">{item.glyph}</span>
              {item.label}
            </NavLink>
          ))}
          {user?.is_admin && (
            <NavLink
              to={adminNavigation.to}
              className={({ isActive }) => `nav-item${isActive ? ' nav-item--active' : ''}`}
            >
              <span className="nav-item__glyph" aria-hidden="true">{adminNavigation.glyph}</span>
              {adminNavigation.label}
            </NavLink>
          )}
        </nav>

        <div className="sidebar__footer">
          <div className="account-summary">
            <span className="account-summary__avatar" aria-hidden="true">
              {user?.email.slice(0, 1).toUpperCase()}
            </span>
            <span>
              <strong>{user?.email}</strong>
              <small>{user?.is_admin ? 'Administración' : 'Cuenta de usuario'}</small>
              <button
                type="button"
                className="text-action account-token"
                onClick={openToken}
                title="Ver y copiar token JWT para conectar con la extensión de VS Code"
              >
                Token para VS Code
              </button>
            </span>
          </div>
          <NavLink
            to="/docs"
            className={({ isActive }) => `nav-item${isActive ? ' nav-item--active' : ''}`}
          >
            <span className="nav-item__glyph" aria-hidden="true">📖</span>
            Documentación
          </NavLink>
          <Button variant="ghost" onClick={logout}>Cerrar sesión</Button>
        </div>
      </aside>

      <main className="main-content" id="contenido" tabIndex={-1}>
        <div className="mobile-bar">
          <NavLink to="/" className="brand" aria-label="DB Health Monitor, inicio">
            <img src="/logo.svg" alt="" width="36" height="36" />
            <strong>DB Health Monitor</strong>
          </NavLink>
          <details className="account-menu" ref={accountMenu} onKeyDown={event => {
            if (event.key === 'Escape' && accountMenu.current) {
              accountMenu.current.open = false
              accountMenu.current.querySelector('summary')?.focus()
            }
          }}>
            <summary>Cuenta</summary>
            <div className="account-menu__body">
              <strong>{user?.email}</strong>
              <NavLink to="/docs" onClick={() => { if (accountMenu.current) accountMenu.current.open = false }}>Documentación</NavLink>
              <button type="button" onClick={openToken}>Token para VS Code</button>
              <button type="button" onClick={logout}>Cerrar sesión</button>
            </div>
          </details>
        </div>
        <Outlet />
      </main>

      <nav className="mobile-nav" aria-label="Navegación móvil">
        {navigation.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === '/'}
            className={({ isActive }) => (isActive ? 'mobile-nav__active' : '')}
          >
            <span aria-hidden="true">{item.glyph}</span>
            <small>{item.label}</small>
          </NavLink>
        ))}
        {user?.is_admin && (
          <NavLink
            to={adminNavigation.to}
            className={({ isActive }) => (isActive ? 'mobile-nav__active' : '')}
          >
            <span aria-hidden="true">{adminNavigation.glyph}</span>
            <small>Actividad</small>
          </NavLink>
        )}
      </nav>

      <dialog className="token-dialog" ref={tokenDialog} aria-labelledby="token-title"
        onClose={() => setActiveToken('')}>
        <h2 id="token-title">Conectar VS Code</h2>
        <p>En la extensión DB Health Monitor, selecciona <strong>Conectar con Token</strong> y pega este token de tu sesión.</p>
        <label className="field"><span>Token de acceso</span>
          <textarea readOnly rows={4} value={activeToken} onFocus={event => event.target.select()} />
        </label>
        <p role="status">{copyStatus}</p>
        <div className="form-actions">
          <Button variant="secondary" onClick={() => tokenDialog.current?.close()}>Cerrar</Button>
          <Button disabled={!activeToken} onClick={() => void copyToken()}>Copiar token</Button>
        </div>
      </dialog>
    </div>
  )
}
