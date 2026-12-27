import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Activity,
  ArrowRight,
  CircleHelp,
  LoaderCircle,
  RefreshCw,
  ShieldCheck,
} from 'lucide-react'
import { apiRequest, type Session } from '../../../../api'
import { resourceRows } from '../formatters'
import { getRoleBasePath, getRoleNavigation } from '../navigation'
import type { WorkspaceRole } from '../types'

type OverviewMetric = {
  label: string
  key: string
  path: string
  scalar?: string
}

export default function OverviewPage({ role, session }: { role: WorkspaceRole; session: Session }) {
  const [counts, setCounts] = useState<Record<string, number | null>>({})
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [refreshKey, setRefreshKey] = useState(0)
  const navigate = useNavigate()

  const metrics = useMemo<OverviewMetric[]>(() => {
    if (role === 'ADMIN' || role === 'ADMINISTRATOR') return [
      { label: 'User accounts', key: 'users', path: '/admin/users/' },
      { label: 'Events', key: 'events', path: '/admin/events/' },
      { label: 'Bookings', key: 'bookings', path: '/admin/bookings/' },
      { label: 'Payments', key: 'payments', path: '/admin/payments/' },
    ]
    if (role === 'ORGANISER') return [
      { label: 'My events', key: 'events', path: '/organiser/events/' },
      { label: 'Promotions', key: 'coupons', path: '/organiser/coupons/' },
    ]
    if (role === 'BOOKING_STAFF') return [
      { label: 'Assigned events', key: 'events', path: '/staff/events/' },
    ]
    return [
      { label: 'Bookings', key: 'bookings', path: '/bookings/' },
      { label: 'Reservations', key: 'reservations', path: '/reservations/' },
      { label: 'Payments', key: 'payments', path: '/payments/' },
      { label: 'Unread updates', key: 'notifications', path: '/notifications/unread-count/', scalar: 'unread_count' },
    ]
  }, [role])

  useEffect(() => {
    let alive = true
    Promise.all(metrics.map(async (metric) => {
      try {
        const result = await apiRequest<unknown>(metric.path)
        const value = metric.scalar && result && typeof result === 'object'
          ? Number((result as Record<string, unknown>)[metric.scalar])
          : resourceRows(result).length
        return [metric.key, Number.isFinite(value) ? value : 0] as const
      } catch {
        return [metric.key, null] as const
      }
    })).then((results) => {
      if (!alive) return
      setCounts(Object.fromEntries(results))
      setError(results.some(([, value]) => value === null)
        ? 'Some summary data could not be loaded. Check your access, then refresh.'
        : '')
      setLoading(false)
    })
    return () => { alive = false }
  }, [metrics, refreshKey])

  const name = session.user.first_name || session.user.username
  const nav = getRoleNavigation(role)
  const basePath = getRoleBasePath(role)
  const goToPage = (key: string) => navigate(`${basePath}/${key}`)

  return (
    <div className="workspace-content">
      <div className="workspace-welcome">
        <div>
          <span className="workspace-overline">YOUR WORKSPACE</span>
          <h1>Good to see you, <em>{name}</em></h1>
          <p>{role === 'CUSTOMER' ? 'A little less planning, a lot more looking forward to it.' : 'Here’s what’s happening across your account today.'}</p>
        </div>
        <button className="workspace-button secondary" onClick={() => { setLoading(true); setError(''); setRefreshKey((value) => value + 1) }}><RefreshCw size={15} /> Refresh overview</button>
      </div>
      {error && <div className="workspace-alert warning"><CircleHelp size={16} />{error}</div>}
      <div className="workspace-metrics">
        {metrics.map((metric) => <button className="metric-card" key={metric.key} onClick={() => goToPage(metric.key === 'notifications' ? 'notifications' : metric.key)}>
          <span>{metric.label}</span>
          <strong>{loading ? <LoaderCircle size={21} className="spin" /> : counts[metric.key] ?? '—'}</strong>
          <small>View details <ArrowRight size={12} /></small>
        </button>)}
      </div>
      <div className="workspace-panel quick-panel">
        <div className="workspace-panel-heading"><div><span className="workspace-overline">QUICK ACCESS</span><h2>Pick up where you left off</h2></div><span className="soft-icon"><Activity size={18} /></span></div>
        <div className="quick-links">
          {nav.filter((item) => item.key !== 'overview').slice(0, 4).map((item) => {
            const Icon = item.icon
            return <button key={item.key} onClick={() => goToPage(item.key)}><span className="quick-icon"><Icon size={18} /></span><span><strong>{item.label}</strong><small>Open {item.label.toLowerCase()}</small></span><ArrowRight size={15} /></button>
          })}
        </div>
      </div>
      <div className="workspace-tip"><ShieldCheck size={17} /><span><strong>Your workspace, your tools.</strong> The menu shows the event and account tools available to you.</span></div>
    </div>
  )
}
