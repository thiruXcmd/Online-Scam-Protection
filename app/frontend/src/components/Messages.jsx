// A small inbox to show the link scanner. Links are plain text and buttons,
// never real <a> links, so nothing is ever visited.
import { useState } from 'react'
import { send } from '../backend'
import { MESSAGES } from '../dummyData'

const RESULT = {
  open: 'Looks safe. Opened (simulated).',
  warn: 'Warning: this link looks suspicious.',
  block: 'Blocked: this link is dangerous and will not open.',
}

export default function Messages({ protect, onWarnedOpen }) {
  // The last tapped message: { id, text, action }. "action" is the scanner's answer.
  const [tapped, setTapped] = useState(null)

  async function tap({ id, link }) {
    if (!protect) return setTapped({ id, text: 'Opened without scanning (simulated).' })
    setTapped({ id, text: 'Scanning...' })
    let result
    try {
      const { action, reasons } = await send('check-url', { url: link })
      result = { id, action, text: [RESULT[action], ...reasons].join(' - ') }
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
    <section className="card">
      <h2>Messages</h2>
      <p className="muted">
        Active Protection is {protect ? 'on' : 'off'}. Only links inside this app can be scanned.
      </p>
      {MESSAGES.map((m) => (
        <div key={m.id} className="message">
          <p>
            <strong>{m.from}:</strong> {m.text}
          </p>
          <button className="link" onClick={() => tap(m)}>
            {m.link}
          </button>
          {tapped?.id === m.id && (
            <div className="notice">
              <p>{tapped.text}</p>
              {tapped.action === 'warn' && (
                <button className="secondary" onClick={() => openAnyway(m)}>
                  Open anyway
                </button>
              )}
            </div>
          )}
        </div>
      ))}
    </section>
  )
}
