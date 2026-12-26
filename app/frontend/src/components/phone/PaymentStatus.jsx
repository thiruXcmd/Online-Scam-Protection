// What happens after the PIN. It decides nothing itself: the backend answers every step, and this
// file only shows the screen that fits the answer.
import { Check, Clock, MessageSquareText, X } from 'lucide-react'
import { whoIs } from '../../dummyData'
import { rupees, when } from '../../format'
import Blocked from './Blocked'
import CodeForm from './CodeForm'
import FaceCheck from './FaceCheck'

export default function PaymentStatus({ payment, busy, error, onStep, onUpdate, onDone }) {
  const { id, status } = payment
  const name = whoIs(payment.receiver).name

  if (status !== 'waiting') {
    const paid = status === 'approved'
    const Icon = paid ? Check : status === 'held' ? Clock : X
    return (
      <div className={`screen centered ${paid ? 'paid' : ''}`}>
        <span className="stamp">
          <Icon />
        </span>
        <p className="huge">{rupees(payment.amount)}</p>
        <h1 role="status">{paid ? `Paid to ${name}` : `Not paid to ${name}`}</h1>
        <p>{paid ? `${when(payment.time)}, payment number ${id}` : payment.message}</p>
        <button onClick={onDone}>Done</button>
      </div>
    )
  }

  // The newest simulated message of this payment, like a notification. Missing after a page reload.
  const sms = (payment.inbox ?? []).filter((m) => m.time >= payment.time).at(-1)

  return (
    <div className="screen">
      {sms && (
        <div className="sms" role="status">
          <MessageSquareText />
          <p>
            <span className="muted">{sms.channel}</span>
            <br />
            {sms.text}
          </p>
        </div>
      )}
      <p className="muted">
        {rupees(payment.amount)} to {name}
      </p>
      {!payment.step && <Blocked busy={busy} onMe={() => onStep('it-was-me', { id })} />}
      {payment.step === 'face' && (
        <FaceCheck
          payment={payment}
          busy={busy}
          onUpdate={onUpdate}
          onSkip={() => onStep('verify-face/skip', { id })}
        />
      )}
      {payment.step === 'code' && (
        // The key gives an empty box for every new try.
        <CodeForm
          key={payment.tries_left}
          payment={payment}
          busy={busy}
          onAnswer={(answer) => onStep('verify', { id, answer })}
        />
      )}
      {error && <p className="notice">{error}</p>}
      <div className="stack">
        {payment.action === 'block' && (
          <button className="danger" disabled={busy} onClick={() => onStep('it-wasnt-me', { id })}>
            It wasn't me, freeze my account
          </button>
        )}
        <button className="link" disabled={busy} onClick={() => onStep('cancel', { id })}>
          Cancel payment
        </button>
      </div>
    </div>
  )
}
