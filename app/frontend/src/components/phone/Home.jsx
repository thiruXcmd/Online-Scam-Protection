// First screen: account card, quick actions, people, bills and the last payments.
import { AtSign, MessageSquareText, QrCode, ScanLine, ShieldCheck } from 'lucide-react'
import { BILLS, ME, PEOPLE } from '../../dummyData'
import Avatar from './Avatar'
import PaymentRow from './PaymentRow'

const ACTIONS = [
  ['scan', 'Scan QR', ScanLine],
  ['new', 'Pay by ID', AtSign],
  ['receive', 'My QR', QrCode],
  ['messages', 'Messages', MessageSquareText],
]

export default function Home({ bank, onOpen, onPerson, onHistory }) {
  const latest = bank.payments.slice(-3).reverse()

  return (
    <div className="screen">
      <p className="brand">
        <ShieldCheck /> SafePay <span className="muted">Demo, dummy money</span>
      </p>

      {bank.hold_until && <p className="notice">Payments are on hold until {bank.hold_until}. Your money is safe.</p>}

      <section className="account">
        <p>{ME.name}</p>
        <p className="account-number">Demo Bank savings ·· 7034</p>
        <div className="account-foot">
          <span>{ME.id}</span>
          <button onClick={() => onOpen('balance')}>Show balance</button>
        </div>
      </section>

      <div className="actions">
        {ACTIONS.map(([name, label, Icon]) => (
          <button key={name} onClick={() => onOpen(name)}>
            <span className="action-icon">
              <Icon />
            </span>
            {label}
          </button>
        ))}
      </div>

      {[['People', PEOPLE], ['Bills', BILLS]].map(([title, list]) => (
        <section key={title}>
          <h2>{title}</h2>
          <div className="faces">
            {list.map((person) => (
              <button key={person.id} onClick={() => onPerson(person.id)}>
                <Avatar person={person} />
                {person.name}
              </button>
            ))}
          </div>
        </section>
      ))}

      <section>
        <div className="heading">
          <h2>Latest payments</h2>
          {latest.length > 0 && (
            <button className="link" onClick={onHistory}>
              See all
            </button>
          )}
        </div>
        {latest.length === 0 && <p className="muted">Payments you make show up here.</p>}
        {latest.map((p) => (
          <PaymentRow key={p.id} payment={p} onClick={() => onOpen('details', { id: p.id })} />
        ))}
      </section>
    </div>
  )
}
