import { Navigate, Route, Routes } from 'react-router-dom'
import type { Session } from '../../../api'
import OverviewPage from '../shared/components/OverviewPage'
import AuditPage from './pages/AuditPage'
import BookingsPage from './pages/BookingsPage'
import EventCategoriesPage from './pages/EventCategoriesPage'
import EventsPage from './pages/EventsPage'
import PaymentsPage from './pages/PaymentsPage'
import RefundsPage from './pages/RefundsPage'
import ReportsPage from './pages/ReportsPage'
import UsersPage from './pages/UsersPage'
import VenuesPage from './pages/VenuesPage'

export default function AdminRoutes({ session }: { session: Session }) {
  return (
    <Routes>
      <Route path="/admin" element={<Navigate to="/admin/overview" replace />} />
      <Route path="/admin/overview" element={<OverviewPage role={session.user.role.toUpperCase() as 'ADMIN'} session={session} />} />
      <Route path="/admin/users" element={<UsersPage session={session} />} />
      <Route path="/admin/event-categories" element={<EventCategoriesPage session={session} />} />
      <Route path="/admin/events" element={<EventsPage session={session} />} />
      <Route path="/admin/bookings" element={<BookingsPage session={session} />} />
      <Route path="/admin/payments" element={<PaymentsPage session={session} />} />
      <Route path="/admin/refunds" element={<RefundsPage session={session} />} />
      <Route path="/admin/venues" element={<VenuesPage session={session} />} />
      <Route path="/admin/reports" element={<ReportsPage session={session} />} />
      <Route path="/admin/audit" element={<AuditPage session={session} />} />
      <Route path="/admin/*" element={<Navigate to="/admin/overview" replace />} />
    </Routes>
  )
}
