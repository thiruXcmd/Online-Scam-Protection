// Top of the demo. Two halves next to each other:
//   Phone    : the payment app, only what a customer sees
//   BankSide : what the bank sees (risk score, log) and the switches that simulate a situation
// On a small screen only one half is shown at a time.
import { useEffect, useState } from 'react'
import { get } from './backend'
import BankSide from './components/bank/BankSide'
import Phone from './components/phone/Phone'
import { CITIES, DEVICES } from './dummyData'

// The user's choices are kept in this browser, so a page reload does not sign them out.
const SAVE_AS = 'safepay-choices'
const NEW_USER = { signedUp: false, location: false, activeProtection: true }

function loadChoices() {
  try {
    return { ...NEW_USER, ...JSON.parse(localStorage.getItem(SAVE_AS)) }
  } catch {
    return NEW_USER
  }
}

export default function App() {
  const [choices, setChoices] = useState(loadChoices)
  const [simulation, setSimulation] = useState({ device: DEVICES[0].id, city: CITIES[0] })
  const [side, setSide] = useState('phone') // which half a small screen shows
  // Payments, freeze and so on, as the backend knows them. null until the first answer.
  const [bank, setBank] = useState(null)
  const [error, setError] = useState('')

  function change(part) {
    const next = { ...choices, ...part }
    localStorage.setItem(SAVE_AS, JSON.stringify(next))
    setChoices(next)
  }

  // Ask the backend for the newest state. Called at the start and after every payment step.
  async function refresh() {
    try {
      const state = await get('dashboard')
      setBank(state)
      setError('')
      return state
    } catch (problem) {
      setError(problem.message)
      return null
    }
  }

  useEffect(() => {
    refresh()
  }, [])

  return (
    <div className={`demo show-${side}`}>
      <div className="side-switch" role="group" aria-label="Which half to show">
        <button aria-pressed={side === 'phone'} onClick={() => setSide('phone')}>
          Phone
        </button>
        <button aria-pressed={side === 'bank'} onClick={() => setSide('bank')}>
          Bank side
        </button>
      </div>
      <main className="phone" aria-label="SafePay app">
        {bank && !error && (
          <Phone bank={bank} choices={choices} onChange={change} simulation={simulation} onRefresh={refresh} />
        )}
        {error && (
          <div className="screen centered">
            <h1>No connection</h1>
            <p className="muted">{error}</p>
            <button onClick={refresh}>Try again</button>
          </div>
        )}
      </main>
      <aside className="bank" aria-label="Bank side">
        <BankSide bank={bank} choices={choices} simulation={simulation} onSimulate={setSimulation} />
      </aside>
    </div>
  )
}
