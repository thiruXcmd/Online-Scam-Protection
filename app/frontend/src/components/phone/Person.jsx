// One receiver: earlier payments like a chat, and the Pay button.
// `codeName` is the name written in a scanned QR code. Anyone can print any name, so we say so.
import { whoIs } from '../../dummyData'
import { rupees, STATUS, when } from '../../format'
import Avatar from './Avatar'
import TopBar from './TopBar'

export default function Person({ person, codeName, payments, onBack, onPay, onDetails }) {
  return (
    <div className="screen with-foot">
      <TopBar onBack={onBack}>
        <Avatar person={person} />
        <div className="grow">
          <h1 className="name">{person.name}</h1>
          {!person.unknown && <p className="muted name">{person.id}</p>}
        </div>
      </TopBar>
      {whoIs(person.id).unknown && (
        <p className="notice">
          {codeName && `The code says "${codeName}", but anyone can print any name. `}
          This ID is not in your contacts. Ask the person to read their ID to you before you pay.
        </p>
      )}
      <div className="chat">
        {payments.length === 0 && <p className="muted">No payments to this ID yet.</p>}
        {payments.map((p) => (
          <button key={p.id} className="bubble" onClick={() => onDetails(p.id)}>
            <span className={p.status === 'approved' ? 'big' : 'big muted'}>{rupees(p.amount)}</span>
            <span className="muted">
              {STATUS[p.status]}, {when(p.time)}
            </span>
          </button>
        ))}
      </div>
      <div className="foot">
        <button className="wide" onClick={onPay}>
          Pay
        </button>
      </div>
    </div>
  )
}
