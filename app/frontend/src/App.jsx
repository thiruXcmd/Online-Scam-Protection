// Top of the app: remembers the shared state and picks which screen to show.
import { useEffect, useState } from 'react'
import { get } from './backend'
import FaceSettings from './components/FaceSettings'
import SignUp from './components/SignUp'
import Pay from './components/Pay'
import Settings from './components/Settings'
import Dashboard from './components/Dashboard'
import TestLab from './components/TestLab'
import TravelMode from './components/TravelMode'

const TABS = ['Pay', 'Settings', 'Dashboard', 'Test lab']

export default function App() {
  const [consent, setConsent] = useState(null) // null until sign-up is finished
  const [settings, setSettings] = useState({ activeProtection: true })
  const [tab, setTab] = useState('Pay')
  // Balance, payments and freeze, as the backend knows them. null until the first answer.
  const [bank, setBank] = useState(null)
  const [error, setError] = useState('')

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
    <main>
      <header>
        <h1>SafePay</h1>
        <p className="muted">Prototype. Dummy money and made-up data.</p>
      </header>

      {error && (
        <section className="card">
          <p>{error}</p>
          <button onClick={refresh}>Try again</button>
        </section>
      )}

      {!consent ? (
        bank && <SignUp enrolled={bank.face_enrolled} onRefresh={refresh} onDone={setConsent} />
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
            {bank && <Pay bank={bank} consent={consent} settings={settings} onRefresh={refresh} />}
          </div>
          {tab === 'Settings' && (
            <>
              <Settings settings={settings} onChange={setSettings} consent={consent} onConsent={setConsent} />
              {bank && <FaceSettings enrolled={bank.face_enrolled} onRefresh={refresh} />}
              {bank && <TravelMode travel={bank.travel} onRefresh={refresh} />}
            </>
          )}
          {tab === 'Dashboard' && bank && <Dashboard counts={bank.counts} payments={bank.payments} />}
          {tab === 'Test lab' && <TestLab />}
        </>
      )}
    </main>
  )
}
