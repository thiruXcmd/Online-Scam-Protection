// Admin view of the saved decision log: counts, a risk-over-time chart and the log itself.
import DecisionTable from './DecisionTable'
import RiskChart from './RiskChart'

export default function Dashboard({ counts, payments }) {
  const tiles = [
    ['Payments', counts.payments],
    // What the engine decided. These three add up to all payments.
    ['Approved at once', counts.approve],
    ['Asked for a check', counts.verify],
    ['Blocked', counts.block],
    ['False positives', counts.false_positives],
  ]

  return (
    <>
      <div className="tiles">
        {tiles.map(([label, value]) => (
          <div key={label} className="card tile">
            <p className="muted">{label}</p>
            <p className="big">{value}</p>
          </div>
        ))}
      </div>
      <p className="muted">
        A false positive is a blocked payment that the user then confirmed with "It was me" and two proofs (face
        and code, or code and PIN).
      </p>
      <RiskChart payments={payments} />
      <DecisionTable payments={payments} />
    </>
  )
}
