import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { login } from '../api'

export function Login() {
  const nav = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  return (
    <form className="login" onSubmit={async e => {
      e.preventDefault()
      try { await login(email, password); nav('/') } catch (err) { setError((err as Error).message) }
    }}>
      <h2>StayDesk login</h2>
      {error && <div className="error">{error}</div>}
      <input type="email" placeholder="Email" value={email} onChange={e => setEmail(e.target.value)} required />
      <input type="password" placeholder="Password" value={password} onChange={e => setPassword(e.target.value)} required />
      <button>Sign in</button>
    </form>
  )
}
