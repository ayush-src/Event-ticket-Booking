import ApiResourcePage from '../../shared/components/ApiResourcePage'
import type { PageSpec, WorkspacePageProps } from '../../shared/types'

const pageSpec: PageSpec = {
    title: 'Verify a ticket',
    description: 'Check ticket and booking validity before allowing entry.',
    operations: [
      { label: 'Verify ticket', method: 'POST', path: '/staff/tickets/verify/', fields: [{ key: 'ticket_code', label: 'Ticket code', required: true }] },
    ],
  }

export default function VerifyPage(props: WorkspacePageProps) {
  return <ApiResourcePage {...props} spec={pageSpec} />
}
