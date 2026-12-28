import ApiResourcePage from '../../shared/components/ApiResourcePage'
import type { PageSpec, WorkspacePageProps } from '../../shared/types'

const pageSpec: PageSpec = {
    title: 'Check in a guest',
    description: 'Scan or enter a ticket code to record entry. Successful tickets can only be checked in once.',
    operations: [
      { label: 'Record check-in', method: 'POST', path: '/staff/tickets/check-in/', fields: [{ key: 'ticket_code', label: 'Ticket code', required: true }] },
    ],
  }

export default function CheckinPage(props: WorkspacePageProps) {
  return <ApiResourcePage {...props} spec={pageSpec} />
}
