import ApiResourcePage from '../../shared/components/ApiResourcePage'
import type { PageSpec, WorkspacePageProps } from '../../shared/types'

const pageSpec: PageSpec = {
    title: 'Payment history',
    description: 'View previous payments. New payments are created during checkout.',
    endpoint: '/payments/',
    operations: [{ label: 'Payment details', method: 'GET', path: '/payments/{payment_id}/', fields: [{ key: 'payment_id', label: 'Payment', kind: 'number', scope: 'path', required: true }] }],
  }

export default function PaymentsPage(props: WorkspacePageProps) {
  return <ApiResourcePage {...props} spec={pageSpec} />
}
