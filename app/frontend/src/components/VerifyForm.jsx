// One box for the one-time code or the PIN. The backend checks the answer, counts the
// tries and decides what comes next (engine/verify.py).
import { useState } from 'react'
import { DEMO_PIN } from '../dummyData'

export default function VerifyForm({ payment, busy, onAnswer }) {
  const [answer, setAnswer] = useState('')
  const isPin = payment.step === 'pin'

  function submit(event) {
    event.preventDefault()
    onAnswer(answer.trim())
  }

  return (
    <form onSubmit={submit}>
      <h2>Check it is you</h2>
      <p>{payment.message}</p>
      {isPin && <p className="muted">The demo PIN is {DEMO_PIN}, unless you changed it after a freeze.</p>}
      {!isPin && !payment.inbox && (
        <p className="muted">The code message is not shown again after a page reload. You can cancel and pay again.</p>
      )}
      <label>
        {isPin ? 'PIN' : 'One-time code'} (tries left: {payment.tries_left})
        <input
          type={isPin ? 'password' : 'text'}
          value={answer}
          onChange={(e) => setAnswer(e.target.value)}
          inputMode="numeric"
          autoComplete="off"
          required
        />
      </label>
      <p>
        <button disabled={busy}>Confirm</button>
      </p>
    </form>
  )
}
