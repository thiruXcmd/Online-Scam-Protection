// Sign-up: the user makes the consent choice. (Face enrollment is planned for later.)
import { useState } from 'react'
import ConsentBoxes from './ConsentBoxes'

export default function SignUp({ onDone }) {
  const [consent, setConsent] = useState({ location: false })

  return (
    <section className="card">
      <h2>Sign up</h2>
      <p>This is optional and can be changed later in Settings.</p>
      <ConsentBoxes consent={consent} onChange={setConsent} />
      <button onClick={() => onDone(consent)}>Finish sign-up</button>
    </section>
  )
}
