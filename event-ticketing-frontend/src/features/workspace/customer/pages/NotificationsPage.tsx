import ApiResourcePage from '../../shared/components/ApiResourcePage'
import type { PageSpec, WorkspacePageProps } from '../../shared/types'

const pageSpec: PageSpec = {
    title: 'Notifications',
    description: 'Booking and account updates sent to you.',
    endpoint: '/notifications/',
    operations: [
      { label: 'Count unread updates', method: 'GET', path: '/notifications/unread-count/' },
      { label: 'Show unread only', method: 'GET', path: '/notifications/?unread=true' },
      { label: 'Mark notification read', method: 'PATCH', path: '/notifications/{notification_id}/read/', fields: [{ key: 'notification_id', label: 'Update', kind: 'number', scope: 'path', required: true }] },
      { label: 'Mark all as read', method: 'POST', path: '/notifications/read-all/' },
    ],
  }

export default function NotificationsPage(props: WorkspacePageProps) {
  return <ApiResourcePage {...props} spec={pageSpec} />
}
