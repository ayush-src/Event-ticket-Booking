import ApiResourcePage from '../../shared/components/ApiResourcePage'
import type { PageSpec, WorkspacePageProps } from '../../shared/types'
import { eventIdField } from '../../shared/pageDefinitions'

const pageSpec: PageSpec = {
    title: 'Assigned events',
    description: 'Events you are authorised to check tickets for.',
    endpoint: '/staff/events/',
    operations: [
      { label: 'View ticket entry history', method: 'GET', path: '/staff/events/{event_id}/check-ins/', fields: [eventIdField] },
    ],
  }

export default function EventsPage(props: WorkspacePageProps) {
  return <ApiResourcePage {...props} spec={pageSpec} />
}
