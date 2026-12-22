// Bar chart of the average risk score per day, drawn with plain divs.
// Hover or tab to a bar to read its value. The log table below is the table view.
export default function RiskChart({ log }) {
  // Group the risk scores by day, keeping the order of the log.
  const days = {}
  for (const entry of log) {
    days[entry.day] = [...(days[entry.day] ?? []), entry.risk]
  }

  return (
    <section className="card">
      <h2>Average risk score per day</h2>
      <p className="muted">Scale 0 to 1</p>
      <div className="chart">
        {Object.entries(days).map(([day, risks]) => {
          const average = risks.reduce((a, b) => a + b, 0) / risks.length
          const text = `${day}: ${average.toFixed(2)} (${risks.length} payment${risks.length > 1 ? 's' : ''})`
          return (
            <div key={day} className="column" tabIndex="0" aria-label={text}>
              <span className="tip">{text}</span>
              <div className="bar" style={{ height: `${average * 100}%` }} />
              <span className="day">{day}</span>
            </div>
          )
        })}
      </div>
    </section>
  )
}
