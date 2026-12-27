import ApiResourcePage from '../../shared/components/ApiResourcePage'
import type { PageSpec, WorkspacePageProps } from '../../shared/types'

const pageSpec: PageSpec = {
    title: 'Refunds',
    description: 'Review refund requests and check whether they have been processed.',
    endpoint: '/admin/refunds/',
  }

export default function RefundsPage(props: WorkspacePageProps) {
  return <ApiResourcePage {...props} spec={pageSpec} />
}
