// One payment in a list. The amount is only dark when money really moved.
import { whoIs } from '../../dummyData'
import { rupees, STATUS, when } from '../../format'
import Avatar from './Avatar'

export default function PaymentRow({ payment, onClick }) {
  const person = whoIs(payment.receiver)
  const paid = payment.status === 'approved'
  return (
    <button className="payment-row" onClick={onClick}>
      <Avatar person={person} />
      <span className="grow">
        <span className="name">{person.name}</span>
        <span className="muted">
          {when(payment.time)}
          {!paid && `, ${STATUS[payment.status].toLowerCase()}`}
        </span>
      </span>
      <span className={paid ? 'number' : 'number muted'}>{rupees(payment.amount)}</span>
    </button>
  )
}
