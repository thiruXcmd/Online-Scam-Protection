// How much? The next screen asks for the PIN.
import { useState } from 'react'
import Avatar from './Avatar'
import TopBar from './TopBar'

export default function Amount({ person, start, warned, holdUntil, onBack, onNext }) {
  const [amount, setAmount] = useState(start ? String(start) : '')

  function type(text) {
    if (/^\d{0,7}(\.\d{0,2})?$/.test(text)) setAmount(text) // digits and at most 2 decimals
  }

  return (
    <form
      className="screen with-foot"
      onSubmit={(event) => {
        event.preventDefault()
        onNext(Number(amount))
      }}
    >
      <TopBar onBack={onBack} />
      <div className="centered-block">
        <Avatar person={person} large />
        <p>Paying {person.name}</p>
        {!person.unknown && <p className="muted">{person.id}</p>}
        <label className="amount">
          <span>₹</span>
          <input
            value={amount}
            onChange={(e) => type(e.target.value)}
            style={{ width: `${Math.max(amount.length, 1) + 0.5}ch` }}
            placeholder="0"
            inputMode="decimal"
            autoComplete="off"
            aria-label="Amount in rupees"
            autoFocus
          />
        </label>
      </div>
      <div className="foot">
        {warned && (
          <p className="notice">
            You opened a suspicious link before this payment, so we check it harder. If someone told you to pay, stop
            and call them on a number you know.
          </p>
        )}
        {holdUntil && <p className="notice">Payments are on hold until {holdUntil}.</p>}
        <p className="muted">From Demo Bank savings ·· 7034</p>
        <button className="wide" disabled={!Number(amount) || Boolean(holdUntil)}>
          Continue
        </button>
      </div>
    </form>
  )
}
