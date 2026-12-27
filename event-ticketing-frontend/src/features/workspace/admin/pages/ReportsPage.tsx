import ApiResourcePage from '../../shared/components/ApiResourcePage'
import type { PageSpec, WorkspacePageProps } from '../../shared/types'
import { reportDateFields } from '../../shared/pageDefinitions'

const pageSpec: PageSpec = {
    title: 'Platform reports',
    description: 'Explore sales, booking trends, refunds, average order value, and payment failures.',
    operations: [
      { label: 'Sales report', method: 'GET', path: '/reports/sales/?date_from={date_from}&date_to={date_to}', fields: reportDateFields },
      { label: 'Cancellation & refund report', method: 'GET', path: '/reports/cancellations-refunds/?date_from={date_from}&date_to={date_to}', fields: reportDateFields },
      { label: 'Booking trends', method: 'GET', path: '/reports/booking-trends/?date_from={date_from}&date_to={date_to}', fields: reportDateFields },
      { label: 'Average booking value', method: 'GET', path: '/reports/average-booking-value/?date_from={date_from}&date_to={date_to}', fields: reportDateFields },
      { label: 'Payment failures', method: 'GET', path: '/reports/payment-failures/?date_from={date_from}&date_to={date_to}', fields: reportDateFields },
    ],
  }

export default function ReportsPage(props: WorkspacePageProps) {
  return <ApiResourcePage {...props} spec={pageSpec} />
}
