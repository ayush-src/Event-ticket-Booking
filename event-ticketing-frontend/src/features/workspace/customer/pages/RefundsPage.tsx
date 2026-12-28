import ApiResourcePage from '../../shared/components/ApiResourcePage'
import type { PageSpec, WorkspacePageProps } from '../../shared/types'

const pageSpec: PageSpec = {
    title: 'Refunds',
    description: 'Refund records and processing status.',
    endpoint: '/refunds/',
    operations: [{ label: 'Refund details', method: 'GET', path: '/refunds/{refund_id}/', fields: [{ key: 'refund_id', label: 'Refund', kind: 'number', scope: 'path', required: true }] }],
  }

export default function RefundsPage(props: WorkspacePageProps) {
  return <ApiResourcePage {...props} spec={pageSpec} />
}
