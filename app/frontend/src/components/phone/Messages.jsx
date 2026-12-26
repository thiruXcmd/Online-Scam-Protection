// A small inbox to show the link scanner. Links are plain text and buttons,
// never real <a> links, so nothing is ever visited.
import { useState } from 'react'
import { send } from '../../backend'
import { MESSAGES } from '../../dummyData'
import TopBar from './TopBar'

const RESULT = {
  open: 'Looks safe. Opened (simulated).',
  warn: 'This link looks suspicious.',
  block: 'Stopped. This link is dangerous and will not open.',
}

export default function Messages({ protect, onBack, onWarnedOpen }) {
  // The last tapped message: { id, text, action }. "action" is the scanner's answer.
  const [tapped, setTapped] = useState(null)

  async function tap({ id, link }) {
    if (!protect) return setTapped({ id, text: 'Opened without scanning (simulated).' })
    setTapped({ id, text: 'Scanning the link...' })
    let result
    try {
      const { action, reasons } = await send('check-url', { url: link })
      result = { id, action, reasons, text: RESULT[action] }
    } catch (problem) {
      result = { id, text: `Not opened, the link could not be scanned. ${problem.message}` }
    }
    // Ignore the answer if the user has tapped another message meanwhile.
    setTapped((now) => (now.id === id ? result : now))
  }

  function openAnyway({ id, link }) {
    setTapped({ id, text: 'Opened (simulated). Your next payment will be checked harder.' })
    onWarnedOpen(link)
  }

  return (
    <div className="screen">
      <TopBar title="Messages" onBack={onBack} />
      <p className="muted">
        Active Protection is {protect ? 'on' : 'off'}. Links you open in other apps cannot be scanned.
      </p>
      {MESSAGES.map((m) => (
        <article key={m.id} className="card">
          <h2>{m.from}</h2>
          <p>{m.text}</p>
          <button className="link" onClick={() => tap(m)}>
            {m.link}
          </button>
          {tapped?.id === m.id && (
            <div className={`notice ${tapped.action === 'block' ? 'danger' : ''}`} role="status">
              <p>{tapped.text}</p>
              {tapped.reasons?.length > 0 && <p className="muted">Why: {tapped.reasons.join(', ')}</p>}
              {tapped.action === 'warn' && (
                <button className="secondary" onClick={() => openAnyway(m)}>
                  Open anyway
                </button>
              )}
            </div>
          )}
        </article>
      ))}
    </div>
  )
}
