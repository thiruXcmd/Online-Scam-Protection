// Shown while the account is frozen: the user must set a new password and PIN.
import { useState } from 'react'
import { send } from '../../backend'

export default function ResetForm({ onDone }) {
  const [password, setPassword] = useState('')
  const [pin, setPin] = useState('')
  const [error, setError] = useState('')

  async function submit(event) {
    event.preventDefault()
    try {
      await send('reset-account', { password, pin })
      onDone()
    } catch (problem) {
      setError(problem.message)
    }
  }

  return (
    <form className="screen" onSubmit={submit}>
      <h1>Account frozen</h1>
      <p>You told us a payment was not yours. Set a new password and PIN before paying again.</p>
      <p className="muted">Demo only: do not type a password you really use.</p>
      <label>
        New password (at least 8 characters)
        <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="off" />
      </label>
      <label>
        New PIN (4 digits)
        <input
          type="password"
          value={pin}
          onChange={(e) => setPin(e.target.value)}
          inputMode="numeric"
          autoComplete="off"
        />
      </label>
      {error && <p className="notice">{error}</p>}
      <button className="wide">Save and unfreeze</button>
    </form>
  )
}
