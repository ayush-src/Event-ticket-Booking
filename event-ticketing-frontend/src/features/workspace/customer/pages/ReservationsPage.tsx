import ApiResourcePage from '../../shared/components/ApiResourcePage'
import type { PageSpec, WorkspacePageProps } from '../../shared/types'

const pageSpec: PageSpec = {
    title: 'My reservations',
    description: 'Your selected seats stay reserved for ten minutes while you check out.',
    endpoint: '/reservations/',
    operations: [
      { label: 'Cancel seat hold', method: 'DELETE', path: '/reservations/{reservation_id}/', fields: [{ key: 'reservation_id', label: 'Reservation', kind: 'number', scope: 'path', required: true }], danger: true },
      { label: 'View price breakdown', method: 'POST', path: '/reservations/{reservation_id}/price-quote/', resultOnly: true, fields: [{ key: 'reservation_id', label: 'Reservation', kind: 'number', scope: 'path', required: true }, { key: 'coupon_code', label: 'Promo code' }] },
      { label: 'Check promo code', method: 'POST', path: '/coupons/validate/', resultOnly: true, fields: [{ key: 'reservation_id', label: 'Reservation', kind: 'number', required: true }, { key: 'coupon_code', label: 'Promo code', required: true }] },
    ],
  }

export default function ReservationsPage(props: WorkspacePageProps) {
  return <ApiResourcePage {...props} spec={pageSpec} />
}
