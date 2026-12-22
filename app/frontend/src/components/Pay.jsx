// Payment screen. "stage" decides what is shown: the form, a one-time code,
// the blocked screen, or the result.
import { useState } from 'react'
import { decide } from '../api'
import { CITIES, KNOWN_RECEIVERS } from '../dummyData'
import Messages from './Messages'
import OtpForm from './OtpForm'
import Blocked from './Blocked'

export default function Pay({ balance, consent, settings, frozen, onRecord, onFreeze, onReset }) {
  const [receiver, setReceiver] = useState(KNOWN_RECEIVERS[0])
  const [amount, setAmount] = useState('500')
  const [city, setCity] = useState(CITIES[0])
  const [fromWarnedLink, setFromWarnedLink] = useState(false)
  const [stage, setStage] = useState('form') // form | otp | blocked | done
  const [payment, setPayment] = useState(null)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  async function submit(event) {
    event.preventDefault()
    const value = Number(amount)
    if (!receiver.trim()) return setError('Enter a receiver.')
    if (!(value > 0)) return setError('Enter an amount above zero.')
    if (value > balance) return setError('Not enough dummy balance.')
    setError('')

    const now = new Date()
    const request = {
      receiver: receiver.trim(),
      amount: value,
      // Location is only sent if the user agreed to it.
      city: consent.location ? city : 'Chennai',
      date: now.toLocaleDateString('en-CA'), // YYYY-MM-DD, same format as the date inputs
      fromWarnedLink,
    }
    const result = await decide(request, settings)
    const next = { ...request, ...result, day: now.toLocaleDateString('en-GB', { day: 'numeric', month: 'short' }) }
    setPayment(next)
    if (result.action === 'approve') finish(next, 'Approved')
    else setStage(result.action === 'otp' ? 'otp' : 'blocked')
  }

  // Save the outcome and show it.
  function finish(current, outcome) {
    onRecord({ day: current.day, receiver: current.receiver, amount: current.amount, risk: current.risk, outcome })
    setMessage(outcome)
    setStage('done')
    setFromWarnedLink(false)
  }

  if (frozen) {
    return (
      <section className="card">
        <h2>Account frozen</h2>
        <p>You told us a payment was not yours. Reset your password and PIN before paying again.</p>
        <button
          onClick={() => {
            onReset()
            setStage('form')
          }}
        >
          Reset my password and PIN (simulated)
        </button>
      </section>
    )
  }

  if (stage === 'form') {
    return (
      <>
        <form className="card" onSubmit={submit}>
          <h2>Pay</h2>
          <p className="muted">Balance: Rs {balance.toLocaleString('en-IN')} (dummy)</p>
          <label>
            Receiver
            <input value={receiver} onChange={(e) => setReceiver(e.target.value)} list="receivers" />
          </label>
          <datalist id="receivers">
            {KNOWN_RECEIVERS.map((r) => (
              <option key={r} value={r} />
            ))}
          </datalist>
          <label>
            Amount (Rs)
            <input type="number" min="1" value={amount} onChange={(e) => setAmount(e.target.value)} />
          </label>
          {consent.location && (
            <label>
              Simulated location
              <select value={city} onChange={(e) => setCity(e.target.value)}>
                {CITIES.map((c) => (
                  <option key={c}>{c}</option>
                ))}
              </select>
            </label>
          )}
          {fromWarnedLink && <p className="notice">This payment follows a warned link, so it is checked harder.</p>}
          {error && <p className="notice">{error}</p>}
          <button>Pay</button>
        </form>
        <Messages protect={settings.activeProtection} onWarnedOpen={() => setFromWarnedLink(true)} />
      </>
    )
  }

  return (
    <section className="card">
      <p className="muted">
        Rs {payment.amount.toLocaleString('en-IN')} to {payment.receiver}. Risk score {payment.risk.toFixed(2)}
        {payment.reasons.length > 0 && `: ${payment.reasons.join(', ').toLowerCase()}`}.
      </p>
      {stage !== 'done' && <p className="notice">Simulated SMS: a payment on your account is being checked.</p>}

      {stage === 'otp' && (
        <>
          <h2>Check it is you</h2>
          <OtpForm
            onPass={() => finish(payment, 'Approved after one-time code')}
            onFail={() => finish(payment, 'Held after wrong code')}
          />
        </>
      )}
      {stage === 'blocked' && (
        <Blocked
          onConfirmed={() => finish(payment, 'Approved after "It was me"')}
          onDenied={() => {
            finish(payment, 'Blocked, account frozen')
            onFreeze()
          }}
          onClose={() => finish(payment, 'Blocked')}
        />
      )}
      {stage === 'done' && (
        <>
          <h2>{message}</h2>
          <button onClick={() => setStage('form')}>New payment</button>
        </>
      )}
    </section>
  )
}
