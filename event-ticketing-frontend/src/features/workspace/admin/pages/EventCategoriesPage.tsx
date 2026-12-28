import ApiResourcePage from '../../shared/components/ApiResourcePage'
import type { PageSpec, WorkspacePageProps } from '../../shared/types'

const pageSpec: PageSpec = {
  title: 'Event categories',
  description: 'Create and manage the categories organisers can use for their events.',
  dataTitle: 'Available categories',
  endpoint: '/admin/event-categories/',
  operations: [
    {
      label: 'Create event category',
      method: 'POST',
      path: '/admin/event-categories/',
      fields: [
        { key: 'name', label: 'Category name', required: true },
        { key: 'description', label: 'Description', kind: 'textarea' },
      ],
    },
  ],
}

export default function EventCategoriesPage(props: WorkspacePageProps) {
  return <ApiResourcePage {...props} spec={pageSpec} />
}
