// Payment screen. It decides nothing itself: the backend answers every step, and this
// file only shows the screen that fits the answer.
import { useState } from 'react'
import { send } from '../backend'
import { CITIES, DEVICES, KNOWN_RECEIVERS } from '../dummyData'
import Blocked from './Blocked'
import FaceCheck from './FaceCheck'
import Messages from './Messages'
import ResetForm from './ResetForm'
import VerifyForm from './VerifyForm'

export default function Pay({ bank, consent, settings, onRefresh }) {
  const [receiver, setReceiver] = useState(KNOWN_RECEIVERS[0])
  const [amount, setAmount] = useState('5000')
  const [city, setCity] = useState(CITIES[0])
  const [device, setDevice] = useState(DEVICES[0].id)
  const [warnedLink, setWarnedLink] = useState(null) // a link the user opened despite the warning
  // The backend's last answer about the current payment. null shows the empty form.
  // After a page reload we continue with the payment that was still waiting.
  const [payment, setPayment] = useState(bank.open_payment)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false) // true while waiting, so a double click cannot send twice

  // Show the backend's answer about the payment.
  async function show(reply) {
    setPayment(reply)
    // Cancelling does not clear the link, or the harder check could be skipped that way.
    if (reply.status === 'approved') setWarnedLink(null)
    await onRefresh()
  }

  // Send one step to the backend and show its answer.
  async function step(path, body) {
    setBusy(true)
    setError('')
    try {
      await show(await send(path, body))
    } catch (problem) {
      setError(problem.message)
      // Go back to what the backend knows, for example after it was restarted.
      const state = await onRefresh()
      if (state) setPayment(state.open_payment)
    }
    setBusy(false)
  }

  function submit(event) {
    event.preventDefault()
    step('decide', {
      receiver,
      amount,
      device,
      // Location is only sent if the user agreed to it. The backend adds the time and travel mode itself.
      city: consent.location ? city : null,
      openedLink: warnedLink,
    })
  }

  if (bank.frozen) {
    return (
      <ResetForm
        onDone={async () => {
          await onRefresh()
          setPayment(null)
        }}
      />
    )
  }

  if (!payment) {
    return (
      <>
        <form className="card" onSubmit={submit}>
          <h2>Pay</h2>
          <p className="muted">Balance: Rs {bank.balance.toLocaleString('en-IN')} (dummy)</p>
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
          <label>
            Simulated device
            <select value={device} onChange={(e) => setDevice(e.target.value)}>
              {DEVICES.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name}
                </option>
              ))}
            </select>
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
          {bank.travel.active && <p className="notice">Travel mode is on until {bank.travel.to}.</p>}
          {warnedLink && <p className="notice">This payment follows a warned link, so it is checked harder.</p>}
          {error && <p className="notice">{error}</p>}
          <button disabled={busy}>{busy ? 'Checking...' : 'Pay'}</button>
        </form>
        <Messages protect={settings.activeProtection} onWarnedOpen={setWarnedLink} />
      </>
    )
  }

  const id = payment.id
  const waiting = payment.status === 'waiting'
  // Only the simulated messages that belong to this payment. Missing after a page reload.
  const messages = (payment.inbox ?? []).filter((m) => m.time >= payment.time)

  return (
    <section className="card">
      <p className="muted">
        Rs {payment.amount.toLocaleString('en-IN')} to {payment.receiver}. Risk score {payment.risk.toFixed(2)}:{' '}
        {payment.reason.toLowerCase()}. (Shown for the demo; a real app would hide this from a thief.)
      </p>
      {waiting &&
        messages.map((m, i) => (
          <p key={i} className="notice">
            {m.channel}: {m.text}
          </p>
        ))}

      {waiting && !payment.step && (
        <Blocked busy={busy} onMe={() => step('it-was-me', { id })} />
      )}
      {waiting && payment.step === 'face' && (
        <FaceCheck
          payment={payment}
          busy={busy}
          onUpdate={show}
          onSkip={() => step('verify-face/skip', { id })}
        />
      )}
      {waiting && payment.step && payment.step !== 'face' && (
        // The key gives an empty box for every new step and try.
        <VerifyForm
          key={`${payment.step}${payment.tries_left}`}
          payment={payment}
          busy={busy}
          onAnswer={(answer) => step('verify', { id, answer })}
        />
      )}
      {waiting && (
        <div className="row">
          {payment.action === 'block' && (
            <button className="danger" disabled={busy} onClick={() => step('it-wasnt-me', { id })}>
              It wasn't me
            </button>
          )}
          <button className="secondary" disabled={busy} onClick={() => step('cancel', { id })}>
            Cancel payment
          </button>
        </div>
      )}

      {!waiting && (
        <>
          <h2>{payment.outcome}</h2>
          {payment.status !== 'approved' && <p>{payment.message}</p>}
          <button onClick={() => setPayment(null)}>New payment</button>
        </>
      )}
      {error && <p className="notice">{error}</p>}
    </section>
  )
}
