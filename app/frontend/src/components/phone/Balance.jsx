// The balance is only shown after the PIN, and forgotten when this screen is closed.
import { useState } from 'react'
import { send } from '../../backend'
import { rupees } from '../../format'
import PinPad from './PinPad'

export default function Balance({ onBack }) {
  const [balance, setBalance] = useState(null)

  if (balance === null) {
    return (
      <PinPad
        title="Enter your PIN"
        onBack={onBack}
        onSubmit={async (pin) => setBalance((await send('balance', { pin })).balance)}
      >
        <p>To see your balance</p>
      </PinPad>
    )
  }
  return (
    <div className="screen centered">
      <p className="muted">Demo Bank savings ·· 7034</p>
      <p className="huge">{rupees(balance)}</p>
      <p className="muted">Dummy money</p>
      <button onClick={onBack}>Done</button>
    </div>
  )
}
