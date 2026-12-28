import type { FieldSpec, Operation, ReferenceLookup, WorkspaceRole } from './types'

export const UNSELECTED_REFERENCE = '__unselected_reference__'

export function referenceLookupForField(field: FieldSpec, role: WorkspaceRole, operation: Operation): ReferenceLookup | undefined {
  if (field.lookup) return field.lookup

  switch (field.key) {
    case 'user_id':
      return { endpoint: '/admin/users/', labelKeys: ['first_name', 'username', 'email'], searchKeys: ['first_name', 'last_name', 'username', 'email', 'id'] }
    case 'staff_id':
      if (operation.method === 'DELETE') {
        return { endpoint: '/organiser/events/{event_id}/staff/', dependsOn: 'event_id', idKey: 'staff_id', labelKeys: ['username', 'email'], searchKeys: ['username', 'email', 'staff_id'] }
      }
      return { endpoint: '/organiser/staff/', labelKeys: ['first_name', 'username', 'email'], searchKeys: ['first_name', 'last_name', 'username', 'email', 'id'] }
    case 'event_id':
      return {
        endpoint: role === 'BOOKING_STAFF' ? '/staff/events/' : role === 'ORGANISER' ? '/organiser/events/' : '/events/',
        labelKeys: ['title', 'event_title'],
        searchKeys: ['title', 'event_title', 'venue', 'category', 'id'],
      }
    case 'venue_id':
      return { endpoint: '/venues/', labelKeys: ['name'], searchKeys: ['name', 'city', 'state', 'address', 'id'] }
    case 'section_id':
      return { endpoint: '/venues/{venue_id}/seat-layout/', dependsOn: 'venue_id', itemsKey: 'sections', labelKeys: ['name'], searchKeys: ['name', 'section_type', 'id'] }
    case 'seat_id':
      return { endpoint: '/venues/{venue_id}/seat-layout/', dependsOn: 'venue_id', itemsKey: 'sections', childItemsKey: 'seats', idKey: 'id', labelKeys: ['section_name', 'row_label', 'seat_number'], searchKeys: ['section_name', 'section_type', 'row_label', 'seat_number', 'seat_type', 'id'] }
    case 'event_seat_id':
      return { endpoint: '/organiser/events/{event_id}/seats/', dependsOn: 'event_id', idKey: 'event_seat_id', labelKeys: ['section', 'row_label', 'seat_number'], searchKeys: ['section', 'section_type', 'row_label', 'seat_number', 'seat_type', 'status', 'event_seat_id'] }
    case 'category_id':
      if (operation.path.includes('ticket-categories')) {
        return { endpoint: '/organiser/events/{event_id}/ticket-categories/', dependsOn: 'event_id', labelKeys: ['name'], searchKeys: ['name', 'description', 'id'] }
      }
      return { endpoint: role === 'ORGANISER' ? '/organiser/event-categories/' : '/event-categories/', labelKeys: ['name'], searchKeys: ['name', 'description', 'id'] }
    case 'ticket_category_id':
      return { endpoint: '/organiser/events/{event_id}/ticket-categories/', dependsOn: 'event_id', labelKeys: ['name'], searchKeys: ['name', 'description', 'id'] }
    case 'booking_id':
      return { endpoint: '/bookings/', labelKeys: ['booking_reference', 'event_title'], searchKeys: ['booking_reference', 'event_title', 'status', 'id'] }
    case 'reservation_id':
      return { endpoint: '/reservations/', labelKeys: ['reservation_reference', 'event_title'], searchKeys: ['reservation_reference', 'event_title', 'status', 'id'] }
    case 'payment_id':
      return { endpoint: '/payments/', labelKeys: ['transaction_reference', 'booking_reference'], searchKeys: ['transaction_reference', 'booking_reference', 'status', 'id'] }
    case 'refund_id':
      return { endpoint: '/refunds/', labelKeys: ['refund_reference'], searchKeys: ['refund_reference', 'booking_reference', 'status', 'id'] }
    case 'coupon_id':
      return { endpoint: '/organiser/coupons/', labelKeys: ['code'], searchKeys: ['code', 'discount_type', 'id'] }
    case 'notification_id':
      return { endpoint: '/notifications/', labelKeys: ['title', 'message'], searchKeys: ['title', 'message', 'type', 'id'] }
    case 'entity_id':
      return { useCurrentData: true, dependsOn: 'entity_type', idKey: 'entity_id', labelKeys: ['action', 'entity_type'], searchKeys: ['action', 'entity_type', 'entity_id'] }
    default:
      return undefined
  }
}
