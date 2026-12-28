import ApiResourcePage from '../../shared/components/ApiResourcePage'
import type { PageSpec, WorkspacePageProps } from '../../shared/types'
import { venueOperations } from '../../shared/pageDefinitions'

const pageSpec: PageSpec = {
    title: 'Venues & seating',
    description: 'Set up your venues, sections, and seating layouts before creating an event.',
    endpoint: '/venues/',
    operations: venueOperations,
  }

export default function VenuesPage(props: WorkspacePageProps) {
  return <ApiResourcePage {...props} spec={pageSpec} />
}
