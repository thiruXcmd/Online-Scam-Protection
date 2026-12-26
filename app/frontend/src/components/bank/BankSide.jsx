// The other half of the demo: everything a customer must not see, and the simulation switches.
import { useState } from 'react'
import Dashboard from './Dashboard'
import LastDecision from './LastDecision'
import Simulation from './Simulation'
import TestLab from './TestLab'

const TABS = ['Live', 'Dashboard', 'Test lab']

export default function BankSide({ bank, choices, simulation, onSimulate }) {
  const [tab, setTab] = useState(TABS[0])
  return (
    <>
      <h1>Bank side</h1>
      <p className="muted">What the fraud engine sees. The customer never gets this information.</p>
      <nav className="tabs">
        {TABS.map((name) => (
          <button key={name} aria-current={tab === name ? 'page' : undefined} onClick={() => setTab(name)}>
            {name}
          </button>
        ))}
      </nav>
      {tab === 'Live' && (
        <>
          <Simulation simulation={simulation} onChange={onSimulate} location={choices.location} />
          {bank && <LastDecision payment={bank.payments.at(-1)} limits={bank.limits} />}
        </>
      )}
      {tab === 'Dashboard' && bank && <Dashboard counts={bank.counts} payments={bank.payments} />}
      {tab === 'Test lab' && <TestLab />}
    </>
  )
}
