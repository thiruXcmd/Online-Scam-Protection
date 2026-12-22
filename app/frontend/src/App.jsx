// Top of the app: remembers the shared state and picks which screen to show.
import { useState } from 'react'
import SignUp from './components/SignUp'
import Pay from './components/Pay'
import Settings from './components/Settings'
import Dashboard from './components/Dashboard'
import TestLab from './components/TestLab'
import { PAST_LOG, USER } from './dummyData'

const TABS = ['Pay', 'Settings', 'Dashboard', 'Test lab']

export default function App() {
  const [consent, setConsent] = useState(null) // null until sign-up is finished
  const [settings, setSettings] = useState({ activeProtection: true, travelMode: false, from: '', to: '' })
  const [tab, setTab] = useState('Pay')
  const [balance, setBalance] = useState(USER.balance)
  const [log, setLog] = useState(PAST_LOG)
  const [frozen, setFrozen] = useState(false)

  // Called once for every finished payment.
  function record(entry) {
    setLog((old) => [...old, entry])
    if (entry.outcome.startsWith('Approved')) setBalance((b) => b - entry.amount)
  }

  return (
    <main>
      <header>
        <h1>SafePay</h1>
        <p className="muted">Prototype. Dummy money and made-up data.</p>
      </header>

      {!consent ? (
        <SignUp onDone={setConsent} />
      ) : (
        <>
          <nav>
            {TABS.map((name) => (
              <button key={name} className={tab === name ? 'tab active' : 'tab'} onClick={() => setTab(name)}>
                {name}
              </button>
            ))}
          </nav>
          {/* Pay stays mounted (only hidden) so a half-done check survives a tab switch */}
          <div hidden={tab !== 'Pay'}>
            <Pay
              balance={balance}
              consent={consent}
              settings={settings}
              frozen={frozen}
              onRecord={record}
              onFreeze={() => setFrozen(true)}
              onReset={() => setFrozen(false)}
            />
          </div>
          {tab === 'Settings' && (
            <Settings settings={settings} onChange={setSettings} consent={consent} onConsent={setConsent} />
          )}
          {tab === 'Dashboard' && <Dashboard log={log} />}
          {tab === 'Test lab' && <TestLab />}
        </>
      )}
    </main>
  )
}
