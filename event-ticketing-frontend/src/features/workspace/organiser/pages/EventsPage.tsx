import ApiResourcePage from '../../shared/components/ApiResourcePage'
import type { PageSpec, WorkspacePageProps } from '../../shared/types'
import { eventIdField, eventFields } from '../../shared/pageDefinitions'

const pageSpec: PageSpec = {
    title: 'Event studio',
    description: 'Create and manage your events, ticket types, schedules, seating, and staff.',
    endpoint: '/organiser/events/',
    operations: [
      {
        label: 'Create a new event',
        method: 'POST',
        path: '/organiser/events/',
        fields: eventFields,
      },
      {
        label: 'Edit event details',
        method: 'PATCH',
        path: '/organiser/events/{event_id}/',
        fields: [
          { key: 'event_id', label: 'Event', kind: 'number', scope: 'path', required: true },
          { key: 'title', label: 'Title' },
          { key: 'description', label: 'Description', kind: 'textarea' },
          { key: 'start_datetime', label: 'Starts at', kind: 'datetime' },
          { key: 'end_datetime', label: 'Ends at', kind: 'datetime' },
        ],
      },
      { label: 'Publish event', method: 'POST', path: '/organiser/events/{event_id}/publish/', fields: [eventIdField] },
      {
        label: 'Change event dates',
        method: 'POST',
        path: '/organiser/events/{event_id}/postpone/',
        fields: [
          { ...eventIdField, scope: 'path' },
          { key: 'start_datetime', label: 'New start', kind: 'datetime', required: true },
          { key: 'end_datetime', label: 'New end', kind: 'datetime', required: true },
          { key: 'booking_start', label: 'Booking starts', kind: 'datetime' },
          { key: 'booking_end', label: 'Booking ends', kind: 'datetime' },
        ],
      },
      { label: 'Cancel event', method: 'POST', path: '/organiser/events/{event_id}/cancel/', fields: [eventIdField], danger: true },
      {
        label: 'Add ticket type',
        method: 'POST',
        path: '/organiser/events/{event_id}/ticket-categories/',
        fields: [
          { ...eventIdField, scope: 'path' },
          { key: 'name', label: 'Section category', kind: 'select', options: ['GENERAL', 'PREMIUM', 'VIP'], required: true },
          { key: 'description', label: 'Description' },
          { key: 'base_price', label: 'Base price', kind: 'number', required: true },
          { key: 'total_quantity', label: 'Quantity', kind: 'number', required: true },
          { key: 'sale_start', label: 'Sale starts', kind: 'datetime', required: true },
          { key: 'sale_end', label: 'Sale ends', kind: 'datetime', required: true },
        ],
      },
      {
        label: 'Edit ticket type',
        method: 'PATCH',
        path: '/organiser/ticket-categories/{category_id}/',
        fields: [
          { key: 'event_id', label: 'Choose event', kind: 'number', scope: 'lookup', required: true },
          { key: 'category_id', label: 'Ticket type', kind: 'number', scope: 'path', required: true },
          { key: 'description', label: 'Description' },
          { key: 'base_price', label: 'Base price', kind: 'number' },
          { key: 'total_quantity', label: 'Quantity', kind: 'number' },
          { key: 'sale_start', label: 'Sale starts', kind: 'datetime' },
          { key: 'sale_end', label: 'Sale ends', kind: 'datetime' },
          { key: 'is_active', label: 'Active', kind: 'checkbox' },
        ],
      },
      { label: 'Add seats to event', method: 'POST', path: '/organiser/events/{event_id}/generate-seats/', fields: [eventIdField] },
      {
        label: 'Change seat availability',
        method: 'PATCH',
        path: '/organiser/events/{event_id}/seats/{event_seat_id}/',
        fields: [
          { ...eventIdField, scope: 'path' },
          { key: 'event_seat_id', label: 'Event seat', kind: 'number', scope: 'path', required: true },
          { key: 'status', label: 'Status', kind: 'select', options: ['AVAILABLE', 'BLOCKED'], required: true },
        ],
      },
      {
        label: 'Assign a staff member',
        method: 'POST',
        path: '/organiser/events/{event_id}/staff/',
        fields: [
          { ...eventIdField, scope: 'path' },
          { key: 'staff_id', label: 'Booking staff member', kind: 'number', required: true },
        ],
      },
      {
        label: 'Remove a staff member',
        method: 'DELETE',
        path: '/organiser/events/{event_id}/staff/{staff_id}/',
        fields: [
          { ...eventIdField, scope: 'path' },
          { key: 'staff_id', label: 'Booking staff member', kind: 'number', scope: 'path', required: true },
        ],
        danger: true,
      },
    ],
  }

export default function EventsPage(props: WorkspacePageProps) {
  return <ApiResourcePage {...props} spec={pageSpec} />
}
