import { Navigate, Route, Routes } from 'react-router-dom'
import type { Session } from '../../../api'
import OverviewPage from '../shared/components/OverviewPage'
import CheckinPage from './pages/CheckinPage'
import EventsPage from './pages/EventsPage'
import LookupPage from './pages/LookupPage'
import VerifyPage from './pages/VerifyPage'

export default function StaffRoutes({ session }: { session: Session }) {
  return (
    <Routes>
      <Route path="/staff" element={<Navigate to="/staff/overview" replace />} />
      <Route path="/staff/overview" element={<OverviewPage role="BOOKING_STAFF" session={session} />} />
      <Route path="/staff/events" element={<EventsPage session={session} />} />
      <Route path="/staff/lookup" element={<LookupPage session={session} />} />
      <Route path="/staff/verify" element={<VerifyPage session={session} />} />
      <Route path="/staff/checkin" element={<CheckinPage session={session} />} />
      <Route path="/staff/*" element={<Navigate to="/staff/overview" replace />} />
    </Routes>
  )
}
