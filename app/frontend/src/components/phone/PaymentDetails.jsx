// Receipt of one payment, with what SafePay checked before the money moved. The risk score is
// left out on purpose: it would teach a thief how to stay below the limit.
import { Check, X } from 'lucide-react'
import { whoIs } from '../../dummyData'
import { rupees, STATUS, when } from '../../format'
import Avatar from './Avatar'
import TopBar from './TopBar'

export default function PaymentDetails({ payment, onBack }) {
  const person = whoIs(payment.receiver)
  const paid = payment.status === 'approved'
  const checks = [[true, 'PIN entered']]
  if (payment.link) checks.push([payment.link === 'open', `Link opened before: scanner said "${payment.link}"`])
  if (payment.action === 'approve') checks.push([true, 'Fraud check: nothing unusual'])
  if (payment.action === 'verify') checks.push([paid, 'Fraud check: we asked for an extra proof'])
  if (payment.action === 'block') checks.push([paid, 'Fraud check: blocked, we asked if it was you'])
  if (payment.face_result && payment.face_result !== 'skipped') {
    const passed = payment.face_result.endsWith('ok')
    checks.push([passed, passed ? 'Face check passed' : 'Face check not passed'])
  }

  return (
    <div className="screen">
      <TopBar title="Payment details" onBack={onBack} />
      <div className="centered-block">
        <Avatar person={person} large />
        <p>To {person.name}</p>
        <p className="huge">{rupees(payment.amount)}</p>
        <p className={paid ? 'good' : 'muted'}>{STATUS[payment.status]}</p>
      </div>
      <section className="card">
        <h2>Checked before paying</h2>
        <ul className="checks">
          {checks.map(([good, text]) => (
            <li key={text} className={good ? 'good' : 'bad'}>
              {good ? <Check aria-label="Fine" /> : <X aria-label="Problem" />}
              <span>{text}</span>
            </li>
          ))}
        </ul>
      </section>
      <dl className="card facts">
        <dt>SafePay ID</dt>
        <dd>{payment.receiver}</dd>
        <dt>Time</dt>
        <dd>{when(payment.time)}</dd>
        <dt>Payment number</dt>
        <dd>{payment.id}</dd>
        <dt>Result</dt>
        <dd>{payment.outcome}</dd>
      </dl>
    </div>
  )
}
