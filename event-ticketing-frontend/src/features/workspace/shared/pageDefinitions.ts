import type { FieldSpec, Operation } from './types'

export const reportDateFields: FieldSpec[] = [
  { key: 'date_from', label: 'From date', kind: 'date', scope: 'query' },
  { key: 'date_to', label: 'To date', kind: 'date', scope: 'query' },
]

export const eventIdField: FieldSpec = { key: 'event_id', label: 'Event', kind: 'number', scope: 'path', required: true }

export const eventFields: FieldSpec[] = [
  { key: 'category_id', label: 'Event category', kind: 'number', required: true },
  { key: 'venue_id', label: 'Venue', kind: 'number', required: true },
  { key: 'title', label: 'Event title', required: true },
  { key: 'description', label: 'Description', kind: 'textarea' },
  { key: 'banner_image', label: 'Banner image URL' },
  { key: 'start_datetime', label: 'Event starts', kind: 'datetime', required: true },
  { key: 'end_datetime', label: 'Event ends', kind: 'datetime', required: true },
  { key: 'booking_start', label: 'Booking opens', kind: 'datetime', required: true },
  { key: 'booking_end', label: 'Booking closes', kind: 'datetime', required: true },
]

export const venueOperations: Operation[] = [
  {
    label: 'Create venue',
    method: 'POST',
    path: '/venues/',
    fields: [
      { key: 'name', label: 'Venue name', required: true },
      { key: 'address', label: 'Address', required: true },
      { key: 'city', label: 'City', required: true },
      { key: 'state', label: 'State', required: true },
      { key: 'country', label: 'Country', required: true },
      { key: 'postal_code', label: 'Postal code', required: true },
      { key: 'total_capacity', label: 'Capacity', kind: 'number', required: true },
    ],
  },
  {
    label: 'Add a venue section',
    method: 'POST',
    path: '/venues/{venue_id}/sections/',
    fields: [
      { key: 'venue_id', label: 'Venue', kind: 'number', scope: 'path', required: true },
      { key: 'name', label: 'Section name', required: true },
      { key: 'section_type', label: 'Ticket type', kind: 'select', options: ['GENERAL', 'PREMIUM', 'VIP'], required: true },
      { key: 'capacity', label: 'Capacity', kind: 'number', required: true },
    ],
  },
  {
    label: 'Add seats to a section',
    method: 'POST',
    path: '/sections/{section_id}/seats/bulk/',
    fields: [
      { key: 'venue_id', label: 'Choose venue', kind: 'number', scope: 'lookup', required: true },
      { key: 'section_id', label: 'Section', kind: 'number', scope: 'path', required: true },
      { key: 'rows', label: 'Seat rows', kind: 'seatRows', required: true, helpText: 'Add each seating row and its seat numbers.' },
    ],
  },
  { label: 'View seating layout', method: 'GET', path: '/venues/{venue_id}/seat-layout/', fields: [{ key: 'venue_id', label: 'Venue', kind: 'number', scope: 'path', required: true }] },
  {
    label: 'Update venue',
    method: 'PATCH',
    path: '/venues/{venue_id}/',
    fields: [
      { key: 'venue_id', label: 'Venue', kind: 'number', scope: 'path', required: true },
      { key: 'name', label: 'Venue name' },
      { key: 'address', label: 'Address' },
      { key: 'city', label: 'City' },
      { key: 'state', label: 'State' },
      { key: 'country', label: 'Country' },
      { key: 'postal_code', label: 'Postal code' },
      { key: 'total_capacity', label: 'Capacity', kind: 'number' },
    ],
  },
  {
    label: 'Update a venue seat',
    method: 'PATCH',
    path: '/seats/{seat_id}/',
    fields: [
      { key: 'venue_id', label: 'Choose venue', kind: 'number', scope: 'lookup', required: true },
      { key: 'seat_id', label: 'Venue seat', kind: 'number', scope: 'path', required: true },
      { key: 'row_label', label: 'Row' },
      { key: 'seat_number', label: 'Seat number' },
      { key: 'seat_type', label: 'Seat type', kind: 'select', options: ['STANDARD', 'PREMIUM', 'VIP', 'ACCESSIBLE'] },
      { key: 'is_accessible', label: 'Accessible', kind: 'checkbox' },
      { key: 'is_blocked', label: 'Blocked', kind: 'checkbox' },
    ],
  },
]
