export type User = {
  id: number
  username: string
  email: string
  first_name: string
  last_name: string | null
  role: string
}

export type AuthResponse = { access: string; refresh: string; user: User }
