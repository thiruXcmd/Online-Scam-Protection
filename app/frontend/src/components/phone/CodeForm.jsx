// The box for the one-time code. The backend checks it, counts the tries and decides what comes
// next (engine/verify.py).
import { useState } from 'react'

export default function CodeForm({ payment, busy, onAnswer }) {
  const [answer, setAnswer] = useState('')

  return (
    <form
      onSubmit={(event) => {
        event.preventDefault()
        onAnswer(answer)
      }}
    >
      <h1>Enter the code</h1>
      {/* "Medium risk" is the first answer of the backend; the customer needs an instruction instead. */}
      <p>{payment.message === payment.reason ? 'We sent you a one-time code to check it is you.' : payment.message}</p>
      {!payment.inbox && (
        <p className="muted">The code message is not shown again after a page reload. You can cancel and pay again.</p>
      )}
      <label>
        One-time code (tries left: {payment.tries_left})
        <input
          className="code"
          value={answer}
          onChange={(e) => setAnswer(e.target.value.replace(/\D/g, ''))}
          inputMode="numeric"
          autoComplete="off"
          maxLength={6}
          required
          autoFocus
        />
      </label>
      <button className="wide" disabled={busy || answer.length < 6}>
        Confirm
      </button>
    </form>
  )
}
