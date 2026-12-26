// The payment app. Remembers which screen is open and the one payment that is being made.
//
// The way of a payment:  Person -> Amount -> PIN -> (backend decides) -> PaymentStatus
import { useState } from 'react'
import { send } from '../../backend'
import { whoIs } from '../../dummyData'
import { rupees } from '../../format'
import Amount from './Amount'
import Balance from './Balance'
import BottomBar from './BottomBar'
import History from './History'
import Home from './Home'
import Messages from './Messages'
import NewPayee from './NewPayee'
import PaymentDetails from './PaymentDetails'
import PaymentStatus from './PaymentStatus'
import Person from './Person'
import PinPad from './PinPad'
import Profile from './Profile'
import Receive from './Receive'
import ResetForm from './ResetForm'
import Scan from './Scan'
import SignUp from './SignUp'

export default function Phone({ bank, choices, onChange, simulation, onRefresh }) {
  // Open screens, the last one is on top: { name, ...what the screen needs }. Back removes one.
  const [stack, setStack] = useState([{ name: 'home' }])
  const [warnedLink, setWarnedLink] = useState(null) // a link the user opened despite the warning
  // The backend's last answer about the current payment, or null.
  // After a page reload we continue with the payment that was still waiting.
  const [payment, setPayment] = useState(bank.open_payment)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false) // true while waiting, so a double click cannot send twice

  const screen = stack.at(-1)
  const open = (name, props) => setStack([...stack, { name, ...props }])
  const back = () => setStack(stack.slice(0, -1))
  const goTo = (name) => setStack(name === 'home' ? [{ name }] : [{ name: 'home' }, { name }])
  const openPerson = (id, props) => open('person', { id, ...props })

  // Show the backend's answer about the payment.
  async function show(reply) {
    setPayment(reply)
    // Cancelling does not clear the link, or the harder check could be skipped that way.
    if (reply.status === 'approved') setWarnedLink(null)
    await onRefresh()
  }

  // The PIN was typed: ask the backend to make the payment. Problems are shown by the PIN screen.
  async function pay(pin) {
    const reply = await send('decide', {
      pin,
      receiver: screen.id,
      amount: screen.amount,
      device: simulation.device,
      // Location is only sent if the user agreed to it. The backend adds the time and travel mode itself.
      city: choices.location ? simulation.city : null,
      openedLink: warnedLink,
    })
    await show(reply)
  }

  // Send one later step (a code, "It was me", ...) and show the answer.
  async function step(path, body) {
    setBusy(true)
    setError('')
    try {
      await show(await send(path, body))
    } catch (problem) {
      setError(problem.message)
      // Go back to what the backend knows, for example after it was restarted.
      const state = await onRefresh()
      if (state) setPayment(state.open_payment)
    }
    setBusy(false)
  }

  function finish() {
    setPayment(null)
    setError('')
    goTo('home')
  }

  if (!choices.signedUp) {
    return (
      <SignUp
        enrolled={bank.face_enrolled}
        onRefresh={onRefresh}
        onDone={(location) => onChange({ location, signedUp: true })}
      />
    )
  }

  if (bank.frozen) {
    return (
      <ResetForm
        onDone={async () => {
          await onRefresh()
          finish()
        }}
      />
    )
  }

  if (payment) {
    return <PaymentStatus payment={payment} busy={busy} error={error} onStep={step} onUpdate={show} onDone={finish} />
  }

  switch (screen.name) {
    case 'person':
      return (
        <Person
          person={whoIs(screen.id)}
          codeName={screen.codeName}
          payments={bank.payments.filter((p) => p.receiver === screen.id)}
          onBack={back}
          onPay={() => open('amount', { id: screen.id, amount: screen.amount })}
          onDetails={(id) => open('details', { id })}
        />
      )
    case 'amount':
      return (
        <Amount
          person={whoIs(screen.id)}
          start={screen.amount}
          warned={Boolean(warnedLink)}
          holdUntil={bank.hold_until}
          onBack={back}
          onNext={(amount) => open('pin', { id: screen.id, amount })}
        />
      )
    case 'pin':
      return (
        <PinPad title="Enter your PIN" onBack={back} onSubmit={pay}>
          <p>
            Paying <strong>{rupees(screen.amount)}</strong> to {whoIs(screen.id).name}
          </p>
          <p className="muted">{screen.id}</p>
        </PinPad>
      )
    case 'balance':
      return <Balance onBack={back} />
    case 'new':
      return <NewPayee onBack={back} onOpen={openPerson} />
    case 'scan':
      return (
        <Scan
          onBack={back}
          // Replaces the scanner, otherwise Back would scan the same code again.
          onPay={(id, props) => setStack([...stack.slice(0, -1), { name: 'person', id, ...props }])}
          onWarnedOpen={setWarnedLink}
        />
      )
    case 'receive':
      return <Receive onBack={back} />
    case 'messages':
      return <Messages protect={choices.activeProtection} onBack={back} onWarnedOpen={setWarnedLink} />
    case 'details':
      return <PaymentDetails payment={bank.payments.find((p) => p.id === screen.id)} onBack={back} />
    default:
  }

  return (
    <>
      {screen.name === 'home' && <Home bank={bank} onOpen={open} onPerson={openPerson} onHistory={() => goTo('history')} />}
      {screen.name === 'history' && <History payments={bank.payments} onDetails={(id) => open('details', { id })} />}
      {screen.name === 'profile' && (
        <Profile bank={bank} choices={choices} onChange={onChange} onRefresh={onRefresh} />
      )}
      <BottomBar current={screen.name} onGo={goTo} />
    </>
  )
}
