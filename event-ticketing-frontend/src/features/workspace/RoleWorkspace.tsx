import type { Session } from '../../api'
import WorkspaceLayout from './shared/components/WorkspaceLayout'
import type { WorkspaceRole } from './shared/types'
import AdminRoutes from './admin/AdminRoutes'
import OrganiserRoutes from './organiser/OrganiserRoutes'
import StaffRoutes from './staff/StaffRoutes'
import CustomerRoutes from './customer/CustomerRoutes'

export default function RoleWorkspace({
  session,
  onLogout,
  onDiscover,
}: {
  session: Session
  onLogout: () => void
  onDiscover?: () => void
}) {
  const role = session.user.role.toUpperCase() as WorkspaceRole
  const routes = role === 'ADMIN' || role === 'ADMINISTRATOR'
    ? <AdminRoutes session={session} />
    : role === 'ORGANISER'
      ? <OrganiserRoutes session={session} />
      : role === 'BOOKING_STAFF'
        ? <StaffRoutes session={session} />
        : <CustomerRoutes session={session} />

  return (
    <WorkspaceLayout role={role} session={session} onLogout={onLogout} onDiscover={onDiscover}>
      {routes}
    </WorkspaceLayout>
  )
}
