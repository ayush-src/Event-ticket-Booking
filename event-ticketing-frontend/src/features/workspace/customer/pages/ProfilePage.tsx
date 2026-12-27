import ApiResourcePage from '../../shared/components/ApiResourcePage'
import type { PageSpec, WorkspacePageProps } from '../../shared/types'

const pageSpec: PageSpec = {
    title: 'My profile & security',
    description: 'Update your profile details or change your password.',
    endpoint: '/auth/me/',
    operations: [
      { label: 'Update profile', method: 'PATCH', path: '/auth/me/', fields: [{ key: 'username', label: 'Username' }, { key: 'first_name', label: 'First name' }, { key: 'last_name', label: 'Last name' }, { key: 'phone', label: 'Phone' }] },
      { label: 'Change password', method: 'POST', path: '/auth/password/change/', fields: [{ key: 'old_password', label: 'Current password', kind: 'password', required: true }, { key: 'new_password', label: 'New password', kind: 'password', required: true }, { key: 'new_password_confirm', label: 'Confirm new password', kind: 'password', required: true }] },
      { label: 'Deactivate account', method: 'POST', path: '/auth/deactivate/', fields: [{ key: 'confirm_deactivate', label: 'Type DEACTIVATE to confirm', scope: 'confirm', required: true, placeholder: 'DEACTIVATE' }], danger: true },
    ],
  }

export default function ProfilePage(props: WorkspacePageProps) {
  return <ApiResourcePage {...props} spec={pageSpec} />
}
