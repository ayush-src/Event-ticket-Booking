import ApiResourcePage from '../../shared/components/ApiResourcePage'
import type { PageSpec, WorkspacePageProps } from '../../shared/types'

const pageSpec: PageSpec = {
    title: 'Recommended for you',
    description: 'Upcoming events picked from your booking history.',
    dataTitle: 'Recommended events',
    endpoint: '/events/recommended/',
  }

export default function RecommendationsPage(props: WorkspacePageProps) {
  return <ApiResourcePage {...props} spec={pageSpec} />
}
