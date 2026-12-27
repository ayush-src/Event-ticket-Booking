# Event Ticketing Backend

Django REST API for an event ticketing system. Shared project configuration is in `config/`, common API utilities are in `common/`, and each business domain has its own app under `apps/`.

## Local setup

1. Copy `.env.example` to `.env` and set your database credentials and a private `SECRET_KEY`.
2. Install local dependencies: `pip install -r requirements/local.txt`.
3. Run checks and tests with `python manage.py check` and `python manage.py test`.
4. Apply migrations with `python manage.py migrate`. Existing event-ticketing tables remain unmanaged; this creates the new `coupon_redemptions` table used to reserve coupon limits during checkout.
5. Start the development server with `python manage.py runserver`.

The local management command uses `config.settings.local`. WSGI and ASGI default to `config.settings.production`; set `DJANGO_SETTINGS_MODULE` explicitly when deploying if needed.

Ticket prices use `TICKET_TAX_RATE` and `TICKET_SERVICE_FEE_RATE` as decimal fractions (`0.10` means 10%); both default to `0.00`. `TICKET_CURRENCY` is an ISO currency code and defaults to `USD`.

All endpoints below are under `/api/v1/`. Unless noted otherwise, send `Authorization: Bearer <access-token>`.

## Event discovery

- `GET /api/v1/event-categories/` lists categories that have published events.
- Administrators manage global event categories with `GET|POST /api/v1/admin/event-categories/`. Organisers can look up all categories for event creation with `GET /api/v1/organiser/event-categories/`.
- `GET /api/v1/events/` lists published events. Optional query parameters: `title` (partial match), `category` (category ID or name), `city` (partial match), and `date` (`YYYY-MM-DD`, event start date).
- `GET /api/v1/events/{id}/` returns a published event with venue and active ticket-category details.
- `GET /api/v1/events/recommended/` requires a customer JWT. It ranks upcoming published events by the customer's confirmed-booking category history, excludes already-booked events, and returns upcoming events by date for customers without booking history.

Event, category, venue, ticket-category, and booking models map to existing database tables and are unmanaged by Django migrations.

## Venue, event, and seat management

Venue management is shared by organisers and administrators because the current venue schema does not contain an owner field.

- `GET|POST /venues/`; `GET|PATCH /venues/{id}/`
- `GET|POST /venues/{id}/sections/`
- `POST /sections/{id}/seats/bulk/` accepts `{"rows":[{"row_label":"A","seat_numbers":["1","2"],"seat_type":"STANDARD"}]}`.
- `GET /venues/{id}/seat-layout/`; `GET|PATCH /seats/{id}/`

Organisers manage their events under `/organiser/events/`: create/list, retrieve/update, publish, postpone, cancel, manage ticket categories and staff, generate seat inventory, and block/unblock event seats. `GET /organiser/staff/` lists active booking staff available for assignment, and `GET /organiser/events/{id}/seats/` returns the seat inventory for an event owned by the organiser. New events start as drafts. Before publishing, create a ticket category for each venue section type (GENERAL, PREMIUM, VIP), then generate the event seat inventory.

Public seat discovery:

- `GET /events/{id}/seats/` returns the live seat map.
- `GET /events/{id}/availability/` returns available seats by ticket category.
- `GET /events/{id}/seats/suggestions/` requires a customer token and supports `section_type`, `seat_type`, `accessible`, and `max_price`.

Reservation endpoints require a customer token:

- `POST /reservations/` with `{"event_seat_ids":[101,102]}` places an atomic 10-minute hold, capped at 8 seats per request.
- `GET /reservations/` lists active holds; `GET|DELETE /reservations/{id}/` views or releases a hold.
- The expiry job is `python manage.py expire_reservations`; run it periodically (for example, once per minute).

## Pricing, coupons, bookings, and payments

- `POST /reservations/{id}/price-quote/` accepts optional `{"coupon_code":"SAVE10"}` and returns a server-calculated subtotal, discount, tax, service fee, final amount, currency, and hold expiry.
- `POST /coupons/validate/` accepts `{"reservation_id":123,"coupon_code":"SAVE10"}` and validates eligibility for that customer's held seats.
- `GET|POST /organiser/coupons/`; `GET|PATCH /organiser/coupons/{id}/`. Organisers must attach coupons to their own event; administrators may also create global coupons by omitting `event_id`.
- `POST /bookings/` accepts `{"reservation_id":123,"coupon_code":"SAVE10"}` and creates a pending booking from an active hold. A zero-value booking is confirmed without a payment.
- `GET /bookings/`, `GET /bookings/{id}/`, and `GET /bookings/{id}/tickets/` provide booking history, details, and issued ticket codes.
- `POST /payments/` accepts `{"booking_id":123,"payment_method":"CARD"}` and requires an `Idempotency-Key` header. Supported simulated methods: `CARD`, `UPI`, `NET_BANKING`, `WALLET`.
- `GET /payments/` and `GET /payments/{id}/` return the customer's payment history and details.

Payments are simulated and currently succeed synchronously; connect a payment provider before accepting real payments. Coupon usage is reserved while a pending booking is active and counted when payment succeeds.

## Cancellation and refunds

- `GET /bookings/{id}/cancellation-preview/` calculates the applicable refund before cancellation.
- `POST /bookings/{id}/cancel/` accepts `{"reason":"..."}`.
- `GET /refunds/` and `GET /refunds/{id}/` show the customer's refund records.

The current policy is a full refund when cancellation is at least 7 days before the event, and no refund inside that window. Event cancellations by organisers queue full refunds. Refund records remain `PENDING` until a payment provider or operational process handles them; no external refund is executed by this API.

## Staff check-in and notifications

Booking staff must be assigned to the event:

- `GET /staff/events/` lists assigned events.
- `GET /staff/bookings/lookup/?booking_reference=...` looks up an event booking.
- `POST /staff/tickets/verify/` accepts `{"ticket_code":"..."}` and checks ticket and booking status.
- `POST /staff/tickets/check-in/` accepts the same body and prevents duplicate successful check-ins.
- `GET /staff/events/{id}/check-ins/` returns that event's check-in history.

Any authenticated user can use `GET /notifications/`, `GET /notifications/unread-count/`, `PATCH /notifications/{id}/read/`, and `POST /notifications/read-all/`. Notification reads and updates are always scoped to the signed-in user.

## Reports and administration

Organisers (scoped to their own events) and administrators can access:

- `GET /organiser/events/{id}/bookings/`
- `GET /organiser/events/{id}/occupancy/`
- `GET /organiser/events/{id}/revenue/`
- `GET /reports/sales/`
- `GET /reports/cancellations-refunds/`
- `GET /reports/booking-trends/`
- `GET /reports/average-booking-value/`

Report endpoints accept optional `date_from` and `date_to` (`YYYY-MM-DD`). `GET /reports/payment-failures/` is administrator-only.

### Creating administrator accounts

Public registration always creates a customer. To bootstrap the first API administrator, run this from the backend project root after configuring the database:

```powershell
.\.venv\Scripts\python.exe manage.py createsuperuser
```

Enter an email, username, first name, and a strong password when prompted. The command assigns the existing `ADMIN` or `ADMINISTRATOR` role; the configured database currently uses `ADMIN`.

To add another administrator once one exists, send `POST /api/v1/admin/users/` with an existing administrator's bearer token:

```json
{
  "username": "new-admin",
  "email": "admin@example.com",
  "first_name": "Admin",
  "last_name": "User",
  "role": "ADMIN",
  "password": "replace-with-a-strong-password",
  "password_confirm": "replace-with-a-strong-password"
}
```

Administrator user-management routes are `GET|POST /admin/users/`, `GET|PATCH /admin/users/{id}/`, and `POST /admin/users/{id}/suspend/` or `/activate/`. These require an administrator JWT.

Administrator monitoring endpoints: `GET /admin/events/`, `/admin/bookings/`, `/admin/payments/`, `/admin/refunds/`, and `/admin/audit-logs/`. Audit logs support `user_id`, `entity_type`, `entity_id`, `action`, `date_from`, and `date_to` filters.

## Schema notes

Existing event, booking, payment, cancellation, refund, ticket, check-in, coupon, notification, and audit tables are mapped as unmanaged models. The only additional business table is `coupon_redemptions`, created by the app migration to preserve coupon usage limits while payment is pending. Optional event recordings and subscriptions are outside the current schema and are not included.
