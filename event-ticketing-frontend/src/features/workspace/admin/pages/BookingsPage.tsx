import ApiResourcePage from '../../shared/components/ApiResourcePage'
import type { PageSpec, WorkspacePageProps } from '../../shared/types'

const pageSpec: PageSpec = {
    title: 'Bookings',
    description: 'Monitor booking status and event ticket totals.',
    endpoint: '/admin/bookings/',
    operations: [
      { label: 'Filter by status', method: 'GET', path: '/admin/bookings/?status={status}', fields: [{ key: 'status', label: 'Booking status', scope: 'query', kind: 'select', options: ['PENDING', 'CONFIRMED', 'CANCELLED', 'FAILED', 'EXPIRED'], required: true }] },
    ],
  }

export default function BookingsPage(props: WorkspacePageProps) {
  return <ApiResourcePage {...props} spec={pageSpec} />
}
