import type { FormEvent } from 'react'
import { ArrowRight, LoaderCircle, LockKeyhole, Ticket, X } from 'lucide-react'

export default function AuthDialog({
  mode,
  error,
  loading,
  onSubmit,
  onClose,
  onSwitch,
}: {
  mode: 'login' | 'register'
  error: string
  loading: boolean
  onSubmit: (event: FormEvent<HTMLFormElement>) => void
  onClose: () => void
  onSwitch: () => void
}) {
  return (
    <div className="modal-backdrop auth-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose() }}>
      <section className="auth-modal" role="dialog" aria-modal="true" aria-labelledby="auth-title">
        <button className="modal-close auth-close" aria-label="Close sign in" onClick={onClose}><X size={20} /></button>
        <div className="auth-decoration"><span className="brand-mark"><Ticket size={21} /></span><span className="auth-sparkle">✳</span></div>
        <div className="eyebrow"><span className="eyebrow-dot" /> YOUR NEXT GOOD THING</div>
        <h2 id="auth-title">{mode === 'login' ? <>Good to have<br />you <em>back.</em></> : <>A little more<br /><em>life, together.</em></>}</h2>
        <p className="auth-description">{mode === 'login' ? 'Sign in to pick up where the good stuff begins.' : 'Create an account and start making plans worth remembering.'}</p>
        <form className="auth-form" onSubmit={onSubmit}>
          {mode === 'register' && <>
            <label>First name<input name="first_name" autoComplete="given-name" placeholder="Your first name" required /></label>
            <label>Last name<input name="last_name" autoComplete="family-name" placeholder="Your last name" /></label>
            <label>Username<input name="username" autoComplete="username" placeholder="Choose a username" required /></label>
          </>}
          <label>Email address<input name="email" type="email" autoComplete="email" placeholder="you@example.com" required /></label>
          <label>Password<input name="password" type="password" autoComplete={mode === 'login' ? 'current-password' : 'new-password'} placeholder="Enter your password" required /></label>
          {mode === 'register' && <label>Confirm password<input name="password_confirm" type="password" autoComplete="new-password" placeholder="Type it once more" required /></label>}
          {error && <p className="inline-error auth-error">{error}</p>}
          <button className="button button-dark full-width auth-submit" type="submit" disabled={loading}>{loading ? <><LoaderCircle size={17} className="spin" /> One moment…</> : <>{mode === 'login' ? 'Sign in' : 'Create my account'} <ArrowRight size={16} /></>}</button>
        </form>
        <p className="auth-switch">{mode === 'login' ? 'New around here?' : 'Already have an account?'} <button onClick={onSwitch}>{mode === 'login' ? 'Create an account' : 'Sign in'}</button></p>
        <p className="auth-terms"><LockKeyhole size={13} /> Your details are kept safe and secure.</p>
      </section>
    </div>
  )
}
