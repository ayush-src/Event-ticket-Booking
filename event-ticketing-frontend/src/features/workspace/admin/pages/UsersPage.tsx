import ApiResourcePage from '../../shared/components/ApiResourcePage'
import type { PageSpec, WorkspacePageProps } from '../../shared/types'

const pageSpec: PageSpec = {
    title: 'User administration',
    description: 'Create staff and organiser accounts, assign roles, and manage access.',
    endpoint: '/admin/users/',
    operations: [
      {
        label: 'Filter accounts',
        method: 'GET',
        path: '/admin/users/?role={role}&status={status}',
        fields: [
          { key: 'role', label: 'Role', scope: 'query', kind: 'select', options: ['ADMIN', 'ORGANISER', 'BOOKING_STAFF', 'CUSTOMER'] },
          { key: 'status', label: 'Account status', scope: 'query', kind: 'select', options: ['active', 'suspended'] },
        ],
      },
      {
        label: 'Create account',
        method: 'POST',
        path: '/admin/users/',
        description: 'Create an organiser, booking staff, or another administrator. Organiser accounts start inactive.',
        fields: [
          { key: 'username', label: 'Username', required: true },
          { key: 'email', label: 'Email', kind: 'text', required: true },
          { key: 'first_name', label: 'First name', required: true },
          { key: 'last_name', label: 'Last name' },
          { key: 'phone', label: 'Phone' },
          { key: 'role', label: 'Role', kind: 'select', options: ['ADMIN', 'ORGANISER', 'BOOKING_STAFF'], required: true },
          { key: 'password', label: 'Temporary password', kind: 'password', required: true },
          { key: 'password_confirm', label: 'Confirm password', kind: 'password', required: true },
        ],
      },
      {
        label: 'Change user role',
        method: 'PATCH',
        path: '/admin/users/{user_id}/',
        description: 'Update the role or profile fields of an existing account.',
        fields: [
          { key: 'user_id', label: 'Account', scope: 'path', kind: 'number', required: true },
          { key: 'role', label: 'Role', scope: 'body', kind: 'select', options: ['ADMIN', 'ORGANISER', 'BOOKING_STAFF', 'CUSTOMER'], required: true },
        ],
      },
      {
        label: 'Suspend account',
        method: 'POST',
        path: '/admin/users/{user_id}/suspend/',
        description: 'This person will be signed out and prevented from signing back in until you reactivate their account.',
        fields: [{ key: 'user_id', label: 'Account', scope: 'path', kind: 'number', required: true }],
        danger: true,
      },
      {
        label: 'Activate account',
        method: 'POST',
        path: '/admin/users/{user_id}/activate/',
        fields: [{ key: 'user_id', label: 'Account', scope: 'path', kind: 'number', required: true }],
      },
    ],
  }

export default function UsersPage(props: WorkspacePageProps) {
  return <ApiResourcePage {...props} spec={pageSpec} />
}
