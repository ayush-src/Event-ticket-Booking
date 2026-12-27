import ApiResourcePage from '../../shared/components/ApiResourcePage'
import type { PageSpec, WorkspacePageProps } from '../../shared/types'

const pageSpec: PageSpec = {
    title: 'Activity history',
    description: 'Review important changes and actions across the platform.',
    endpoint: '/admin/audit-logs/',
    operations: [
      {
        label: 'Search activity',
        method: 'GET',
        path: '/admin/audit-logs/?user_id={user_id}&entity_type={entity_type}&entity_id={entity_id}&action={action}&date_from={date_from}&date_to={date_to}',
        fields: [
          { key: 'user_id', label: 'Account', kind: 'number', scope: 'query' },
          { key: 'entity_type', label: 'Record type', kind: 'select', options: ['BOOKING', 'PAYMENT', 'COUPON', 'TICKET'], scope: 'query' },
          { key: 'entity_id', label: 'Related record', kind: 'number', scope: 'query', helpText: 'Choose a record type first, then search the activity shown above.' },
          { key: 'action', label: 'Action', scope: 'query' },
          { key: 'date_from', label: 'From', kind: 'date', scope: 'query' },
          { key: 'date_to', label: 'To', kind: 'date', scope: 'query' },
        ],
      },
    ],
  }

export default function AuditPage(props: WorkspacePageProps) {
  return <ApiResourcePage {...props} spec={pageSpec} />
}
