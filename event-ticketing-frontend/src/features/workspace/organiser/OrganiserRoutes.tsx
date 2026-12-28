import { Navigate, Route, Routes } from 'react-router-dom'
import type { Session } from '../../../api'
import OverviewPage from '../shared/components/OverviewPage'
import CouponsPage from './pages/CouponsPage'
import EventsPage from './pages/EventsPage'
import ReportsPage from './pages/ReportsPage'
import VenuesPage from './pages/VenuesPage'

export default function OrganiserRoutes({ session }: { session: Session }) {
  return (
    <Routes>
      <Route path="/organiser" element={<Navigate to="/organiser/overview" replace />} />
      <Route path="/organiser/overview" element={<OverviewPage role="ORGANISER" session={session} />} />
      <Route path="/organiser/events" element={<EventsPage session={session} />} />
      <Route path="/organiser/venues" element={<VenuesPage session={session} />} />
      <Route path="/organiser/coupons" element={<CouponsPage session={session} />} />
      <Route path="/organiser/reports" element={<ReportsPage session={session} />} />
      <Route path="/organiser/*" element={<Navigate to="/organiser/overview" replace />} />
    </Routes>
  )
}
