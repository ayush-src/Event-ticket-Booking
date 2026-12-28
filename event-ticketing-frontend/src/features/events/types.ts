export type EventCategory = { id: number; name: string; description: string | null }
export type Venue = { id: number; name: string; city: string; state: string; country: string }
export type TicketCategory = {
  id: number
  name: string
  description: string | null
  base_price: string
  total_quantity: number
}
export type EventSummary = {
  id: number
  title: string
  description: string
  banner_image: string | null
  start_datetime: string
  end_datetime: string
  category: EventCategory
  venue: Venue
}
export type EventDetail = EventSummary & { ticket_categories: TicketCategory[] }
export type EventSeat = {
  event_seat_id: number
  section: string
  section_type: string
  row_label: string
  seat_number: string
  seat_type: string
  is_accessible: boolean
  status: string
  current_price: string
}
