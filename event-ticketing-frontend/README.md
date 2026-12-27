# Gather frontend

A responsive React + TypeScript event-ticketing storefront for the Django API.

## Start locally

1. Start the Django API from the backend project:

   ```powershell
   .\.venv\Scripts\python.exe manage.py runserver
   ```

2. In a second terminal, from the backend project root enter the sibling frontend folder, install packages, and start Vite:

   ```powershell
   Set-Location ..\event-ticketing-frontend
   npm install
   npm run dev
   ```

   Open the local URL printed by Vite. The development server proxies `/api` and `/media` to `http://127.0.0.1:8000`, so the browser can reach Django without a separate CORS setup.

3. Build and lint:

   ```powershell
   npm run build
   npm run lint
   ```

Set `VITE_API_BASE_URL` and `VITE_TICKET_CURRENCY` in a local `.env` file to configure the API prefix and currency shown before the server quote (defaults to `/api/v1` and `USD`). For a separate API host, configure your deployment server to proxy `/api` and `/media`, or set the API base URL to the deployed API's `/api/v1` URL.

## Included customer journey

- Browse and search published events; filter by category or city.
- Register or sign in with the API's email/password JWT endpoints.
- Inspect seat availability, select up to eight seats, and place a temporary reservation.
- Request a server-side price quote, apply a coupon, create a booking, and submit the API's simulated payment.
- Review booking history and retrieve issued ticket codes.

Access and refresh tokens are stored in browser local storage. Access tokens are refreshed on `401` responses; sign out calls the API to blacklist the refresh token.

The payment endpoint in this backend is simulated. This frontend does not collect or store real card details.

## Routes and role workspaces

The app uses React Router and deep links are supported:

- `/` — event discovery and seat checkout
- `/login` and `/register` — shared email/password authentication routes
- `/tickets` — customer booking and ticket history
- `/account/*` — customer workspace
- `/admin/*` — administrator workspace
- `/organiser/*` — event organiser workspace
- `/staff/*` — booking staff workspace

The backend exposes one login endpoint. After sign-in, the API's `user.role` selects the matching workspace; the API remains responsible for authorizing every request.

Workspace page components and API definitions are grouped by role under `src/features/workspace/{admin,organiser,staff,customer}/pages`. Shared workspace layout, navigation, overview, styling, and API form/table components live under `src/features/workspace/shared`. The storefront page and its styling, event cards, tickets, reservations, and authentication components are grouped under their respective `src/features` folders; `src/App.tsx` is the application entry point.
