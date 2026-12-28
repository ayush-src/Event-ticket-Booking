import { Navigate, Route, Routes } from 'react-router-dom'
import type { Session } from '../../../api'
import OverviewPage from '../shared/components/OverviewPage'
import BookingsPage from './pages/BookingsPage'
import NotificationsPage from './pages/NotificationsPage'
import PaymentsPage from './pages/PaymentsPage'
import ProfilePage from './pages/ProfilePage'
import RecommendationsPage from './pages/RecommendationsPage'
import RefundsPage from './pages/RefundsPage'
import ReservationsPage from './pages/ReservationsPage'

export default function CustomerRoutes({ session }: { session: Session }) {
  return (
    <Routes>
      <Route path="/account" element={<Navigate to="/account/overview" replace />} />
      <Route path="/account/overview" element={<OverviewPage role="CUSTOMER" session={session} />} />
      <Route path="/account/recommendations" element={<RecommendationsPage session={session} />} />
      <Route path="/account/reservations" element={<ReservationsPage session={session} />} />
      <Route path="/account/bookings" element={<BookingsPage session={session} />} />
      <Route path="/account/payments" element={<PaymentsPage session={session} />} />
      <Route path="/account/refunds" element={<RefundsPage session={session} />} />
      <Route path="/account/notifications" element={<NotificationsPage session={session} />} />
      <Route path="/account/profile" element={<ProfilePage session={session} />} />
      <Route path="/account/*" element={<Navigate to="/account/overview" replace />} />
    </Routes>
  )
}
