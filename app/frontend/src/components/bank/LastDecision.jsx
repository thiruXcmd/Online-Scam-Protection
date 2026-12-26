// The newest payment as the engine judged it: the score on a scale with the three zones.
import { whoIs } from '../../dummyData'
import { faceResult, rupees, signs, when } from '../../format'

const ZONES = { approve: 'Approve', verify: 'Ask for a proof', block: 'Block' }

export default function LastDecision({ payment, limits }) {
  if (!payment) {
    return (
      <section className="card">
        <h2>Latest decision</h2>
        <p className="muted">Make a payment on the phone and its risk score appears here.</p>
      </section>
    )
  }
  const widths = {
    approve: limits.approve_below,
    verify: limits.block_from - limits.approve_below,
    block: 1 - limits.block_from,
  }
  return (
    <section className="card">
      <h2>Latest decision</h2>
      <p className="muted">
        {rupees(payment.amount)} to {whoIs(payment.receiver).name}, {when(payment.time)}
      </p>
      <div className="verdict">
        <span className="huge">{payment.risk.toFixed(2)}</span>
        <span className={`zone-name ${payment.action}`}>{ZONES[payment.action]}</span>
      </div>
      <div className="scale" role="img" aria-label={`Risk ${payment.risk.toFixed(2)} on a scale from 0 to 1`}>
        {Object.entries(widths).map(([zone, width]) => (
          <span key={zone} className={`zone ${zone}`} style={{ flexGrow: width }} />
        ))}
        <span className="marker" style={{ left: `${payment.risk * 100}%` }} />
      </div>
      <div className="scale-marks">
        <span style={{ left: 0 }}>0</span>
        <span style={{ left: `${limits.approve_below * 100}%` }}>{limits.approve_below}</span>
        <span style={{ left: `${limits.block_from * 100}%` }}>{limits.block_from}</span>
      </div>
      <dl className="facts">
        <dt>Reason</dt>
        <dd>{payment.reason}</dd>
        <dt>Warning signs</dt>
        <dd>{signs(payment)}</dd>
        <dt>Link opened before</dt>
        <dd>{payment.link ? `yes, scanner: ${payment.link}` : 'no'}</dd>
        <dt>Face checks</dt>
        <dd>{faceResult(payment)}</dd>
        <dt>Outcome</dt>
        <dd>{payment.outcome}</dd>
      </dl>
    </section>
  )
}
