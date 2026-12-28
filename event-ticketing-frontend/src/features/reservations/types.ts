export type Reservation = {
  id: number
  reservation_reference: string
  event_id: number
  status: string
  expires_at: string
  seats: { event_seat_id: number; section: string; row_label: string; seat_number: string; price: string }[]
}

export type Quote = {
  subtotal: string
  discount_amount: string
  tax_amount: string
  service_fee: string
  final_amount: string
  currency: string
  expires_at: string
}
