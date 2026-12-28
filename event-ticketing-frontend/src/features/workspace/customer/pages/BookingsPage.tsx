import ApiResourcePage from '../../shared/components/ApiResourcePage'
import type { PageSpec, WorkspacePageProps } from '../../shared/types'

const pageSpec: PageSpec = {
    title: 'My bookings',
    description: 'Bookings, cancellations, and ticket codes for your account.',
    endpoint: '/bookings/',
    operations: [
      { label: 'Booking details', method: 'GET', path: '/bookings/{booking_id}/', fields: [{ key: 'booking_id', label: 'Booking', kind: 'number', scope: 'path', required: true }] },
      { label: 'View tickets', method: 'GET', path: '/bookings/{booking_id}/tickets/', fields: [{ key: 'booking_id', label: 'Booking', kind: 'number', scope: 'path', required: true }] },
      { label: 'Review cancellation details', method: 'GET', path: '/bookings/{booking_id}/cancellation-preview/', fields: [{ key: 'booking_id', label: 'Booking', kind: 'number', scope: 'path', required: true }] },
      { label: 'Cancel booking', method: 'POST', path: '/bookings/{booking_id}/cancel/', fields: [{ key: 'booking_id', label: 'Booking', kind: 'number', scope: 'path', required: true }, { key: 'reason', label: 'Reason', kind: 'textarea', required: true }], danger: true },
    ],
  }

export default function BookingsPage(props: WorkspacePageProps) {
  return <ApiResourcePage {...props} spec={pageSpec} />
}
