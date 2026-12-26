// Every payment from the saved log, newest first, grouped by month.
import { useState } from 'react'
import { whoIs } from '../../dummyData'
import { rupees } from '../../format'
import PaymentRow from './PaymentRow'

export default function History({ payments, onDetails }) {
  const [search, setSearch] = useState('')
  const words = search.trim().toLowerCase()
  const found = payments.filter((p) => `${whoIs(p.receiver).name} ${p.receiver}`.toLowerCase().includes(words)).reverse()
  const months = Object.groupBy(found, (p) =>
    new Date(p.time).toLocaleDateString('en-GB', { month: 'long', year: 'numeric' }),
  )

  return (
    <div className="screen">
      <h1>History</h1>
      <input
        type="search"
        value={search}
        onChange={(e) => setSearch(e.target.value)}
        placeholder="Search by name or ID"
        aria-label="Search by name or ID"
      />
      {found.length === 0 && <p className="muted">{words ? 'No payment found.' : 'Payments you make show up here.'}</p>}
      {Object.entries(months).map(([month, list]) => (
        <section key={month}>
          <div className="heading">
            <h2>{month}</h2>
            <span className="muted">
              {rupees(list.filter((p) => p.status === 'approved').reduce((sum, p) => sum + p.amount, 0))} paid
            </span>
          </div>
          {list.map((p) => (
            <PaymentRow key={p.id} payment={p} onClick={() => onDetails(p.id)} />
          ))}
        </section>
      ))}
    </div>
  )
}
