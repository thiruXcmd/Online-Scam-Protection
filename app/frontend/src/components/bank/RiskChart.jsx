// Bar chart of the average risk score per day, drawn with plain divs.
// Hover or tab to a bar to read its value. The log below holds the exact numbers.
import { useState } from 'react'

const DAYS = 14

export default function RiskChart({ payments }) {
  const [today] = useState(() => new Date()) // read once, when the tab is opened
  // One place for every day, also without payments. Skipping those would bend the time axis.
  const days = []
  for (let back = DAYS - 1; back >= 0; back--) {
    const date = new Date(today)
    date.setDate(date.getDate() - back)
    const key = date.toLocaleDateString('en-CA') // YYYY-MM-DD, how the log's times start
    const risks = payments.filter((p) => p.time.startsWith(key)).map((p) => p.risk)
    const average = risks.length ? risks.reduce((a, b) => a + b, 0) / risks.length : null
    const day = date.toLocaleDateString('en-GB', { day: 'numeric', month: 'short' })
    const text =
      average === null
        ? `${day}: no payments`
        : `${day}: ${average.toFixed(2)} (${risks.length} payment${risks.length > 1 ? 's' : ''})`
    days.push({ key, day, average, text })
  }

  return (
    <section className="card">
      <h2>Average risk score per day</h2>
      <p className="muted">Last {DAYS} days. 0 looks safe, 1 looks like fraud. No bar means no payments.</p>
      <div className="chart">
        {[0.5, 1].map((value) => (
          <span key={value} className="gridline" style={{ bottom: `${value * 100}%` }}>
            {value}
          </span>
        ))}
        {days.map(({ key, day, average, text }) => (
          <div key={key} className="column" role="img" tabIndex="0" aria-label={text}>
            <span className="tip">{text}</span>
            {average !== null && <div className="bar" style={{ height: `${average * 100}%` }} />}
            <span className="day">{day}</span>
          </div>
        ))}
      </div>
    </section>
  )
}
