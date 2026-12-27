export type Booking = {
  id: number
  booking_reference: string
  event_id: number
  event_title: string
  total_ticket_amount: string
  discount_amount: string
  tax_amount: string
  service_fee: string
  final_amount: string
  status: string
  booked_at: string | null
  created_at: string
}

export type TicketItem = { id: number; ticket_code: string; status: string; issued_at: string }
