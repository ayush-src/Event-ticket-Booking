import ApiResourcePage from '../../shared/components/ApiResourcePage'
import type { PageSpec, WorkspacePageProps } from '../../shared/types'
import { reportDateFields, eventIdField } from '../../shared/pageDefinitions'

const pageSpec: PageSpec = {
    title: 'Event reports',
    description: 'Track sales, occupancy, event revenue, booking trends, and refunds.',
    operations: [
      { label: 'Sales', method: 'GET', path: '/reports/sales/?date_from={date_from}&date_to={date_to}', fields: reportDateFields },
      { label: 'Booking trends', method: 'GET', path: '/reports/booking-trends/?date_from={date_from}&date_to={date_to}', fields: reportDateFields },
      { label: 'Cancellations & refunds', method: 'GET', path: '/reports/cancellations-refunds/?date_from={date_from}&date_to={date_to}', fields: reportDateFields },
      { label: 'Average booking value', method: 'GET', path: '/reports/average-booking-value/?date_from={date_from}&date_to={date_to}', fields: reportDateFields },
      { label: 'Event bookings', method: 'GET', path: '/organiser/events/{event_id}/bookings/', fields: [eventIdField] },
      { label: 'Event occupancy', method: 'GET', path: '/organiser/events/{event_id}/occupancy/', fields: [eventIdField] },
      { label: 'Event revenue by category', method: 'GET', path: '/organiser/events/{event_id}/revenue/', fields: [eventIdField] },
    ],
  }

export default function ReportsPage(props: WorkspacePageProps) {
  return <ApiResourcePage {...props} spec={pageSpec} />
}
