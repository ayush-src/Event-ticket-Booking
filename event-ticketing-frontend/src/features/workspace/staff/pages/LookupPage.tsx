import ApiResourcePage from '../../shared/components/ApiResourcePage'
import type { PageSpec, WorkspacePageProps } from '../../shared/types'

const pageSpec: PageSpec = {
    title: 'Booking lookup',
    description: 'Search a booking reference for an event you are assigned to.',
    operations: [
      {
        label: 'Look up booking',
        method: 'GET',
        path: '/staff/bookings/lookup/?booking_reference={booking_reference}',
        fields: [{ key: 'booking_reference', label: 'Booking reference', required: true, scope: 'query' }],
      },
    ],
  }

export default function LookupPage(props: WorkspacePageProps) {
  return <ApiResourcePage {...props} spec={pageSpec} />
}
