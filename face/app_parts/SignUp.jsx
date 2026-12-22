// Sign-up: step 1 face enrollment (real camera, or skip), step 2 consent.
import { useState } from 'react'
import ConsentBoxes from './ConsentBoxes'
import EnrollCamera from './EnrollCamera'

export default function SignUp({ onDone }) {
  const [enrolled, setEnrolled] = useState(false)
  const [consent, setConsent] = useState({ location: false, photo: false })

  if (!enrolled) {
    return (
      <section className="card">
        <h2>Step 1 of 2: Set up face check</h2>
        <p>
          We take a few camera pictures, turn them into a list of numbers (an embedding), store that
          encrypted and throw the pictures away.
        </p>
        <p>Turning the camera on means you agree to this.</p>
        <EnrollCamera onDone={() => setEnrolled(true)} />
        <p>
          <button className="link" onClick={() => setEnrolled(true)}>
            Skip for this demo (no camera)
          </button>
        </p>
      </section>
    )
  }

  return (
    <section className="card">
      <h2>Step 2 of 2: Your choices</h2>
      <p>Both are optional and can be changed later in Settings.</p>
      <ConsentBoxes consent={consent} onChange={setConsent} />
      <button onClick={() => onDone(consent)}>Finish sign-up</button>
    </section>
  )
}
