import { useState, type ReactNode } from 'react'
import { NavLink, useLocation, useNavigate } from 'react-router-dom'
import {
  ArrowRight,
  ArrowLeft,
  ChevronDown,
  CircleHelp,
  LogOut,
  Menu,
  ShieldCheck,
  Ticket,
} from 'lucide-react'
import type { Session } from '../../../../api'
import { getRoleBasePath, getRoleNavigation, roleName } from '../navigation'
import type { WorkspaceRole } from '../types'
import './workspace.css'

function initials(user: Session['user']) {
  const first = user.first_name?.trim().charAt(0) || ''
  const last = user.last_name?.trim().charAt(0) || ''
  return `${first}${last}`.toUpperCase() || user.email.charAt(0).toUpperCase()
}

export default function WorkspaceLayout({
  role,
  session,
  onLogout,
  onDiscover,
  children,
}: {
  role: WorkspaceRole
  session: Session
  onLogout: () => void
  onDiscover?: () => void
  children: ReactNode
}) {
  const [mobileNav, setMobileNav] = useState(false)
  const [profileMenu, setProfileMenu] = useState(false)
  const location = useLocation()
  const navigate = useNavigate()
  const nav = getRoleNavigation(role)
  const basePath = getRoleBasePath(role)
  const currentKey = location.pathname.slice(basePath.length).split('/')[1] || 'overview'
  const currentLabel = nav.find((item) => item.key === currentKey)?.label || 'Overview'
  const name = session.user.first_name || session.user.username

  return (
    <div className="role-workspace">
      <aside className={`workspace-sidebar ${mobileNav ? 'mobile-open' : ''}`}>
        <div className="workspace-brand"><span className="workspace-brand-mark"><Ticket size={19} /></span><span>gather<span>.</span></span></div>
        <div className="workspace-side-label">WORKSPACE</div>
        <nav className="workspace-nav" aria-label={`${roleName(role)} navigation`}>
          {nav.map((item) => {
            const Icon = item.icon
            return <NavLink
              key={item.key}
              to={`${basePath}/${item.key}`}
              end
              className={({ isActive }) => isActive ? 'workspace-nav-item selected' : 'workspace-nav-item'}
              onClick={() => setMobileNav(false)}
            ><Icon size={17} /><span>{item.label}</span><span className="nav-selected-dot" /></NavLink>
          })}
        </nav>
        <div className="workspace-sidebar-bottom">
          {role === 'CUSTOMER' && onDiscover && <button className="workspace-discover-back" onClick={() => { onDiscover(); navigate('/') }}><ArrowLeft size={14} /> Back to event discovery</button>}
          <div className="help-card"><span><CircleHelp size={17} /></span><strong>Need a hand?</strong><p>Choose a section from the menu to manage your bookings and event tools.</p></div>
          <button className="workspace-account" onClick={() => setProfileMenu((open) => !open)}><span className="workspace-avatar">{initials(session.user)}</span><span><strong>{name}</strong><small>{roleName(role)}</small></span><ChevronDown size={14} /></button>
          {profileMenu && <div className="workspace-account-menu"><span>{session.user.email}</span><button onClick={onLogout}><LogOut size={14} /> Sign out</button></div>}
        </div>
      </aside>
      {mobileNav && <button className="workspace-mobile-scrim" aria-label="Close menu" onClick={() => setMobileNav(false)} />}
      <div className="workspace-main">
        <header className="workspace-topbar">
          <button className="workspace-mobile-trigger" aria-label="Open navigation" onClick={() => setMobileNav(true)}><Menu size={20} /></button>
          <div className="workspace-breadcrumb"><span>Gather</span><ArrowRight size={13} /><strong>{currentLabel}</strong></div>
          <div className="workspace-top-actions"><span className="secure-status"><ShieldCheck size={14} /> Secure workspace</span><span className="topbar-divider" /><button className="workspace-top-avatar" title={`${name} · ${roleName(role)}`} onClick={() => setProfileMenu((open) => !open)}>{initials(session.user)}</button></div>
        </header>
        <main className="workspace-main-content">{children}</main>
        <footer className="workspace-footer"><span>Gather</span><span>{roleName(role)} workspace</span></footer>
      </div>
    </div>
  )
}
