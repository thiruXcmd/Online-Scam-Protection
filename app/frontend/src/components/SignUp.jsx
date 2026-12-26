// Sign-up: step 1 sets up the face check (can be skipped), step 2 is the location choice.
import { useState } from 'react'
import ConsentBoxes from './ConsentBoxes'
import EnrollCamera from './EnrollCamera'
import FaceConsent from './FaceConsent'

export default function SignUp({ enrolled, onRefresh, onDone }) {
  const [step, setStep] = useState(1)
  const [consent, setConsent] = useState({ location: false })

  if (step === 1) {
    return (
      <section className="card">
        <h2>Step 1 of 2: Face check</h2>
        {enrolled ? (
          <>
            <p>Your face is already set up on this computer. You can replace or delete it in Settings.</p>
            <button onClick={() => setStep(2)}>Continue</button>
          </>
        ) : (
          <>
            <p>Risky payments then ask for your face first. A blocked payment needs your face and a code.</p>
            <FaceConsent />
            <EnrollCamera
              onDone={async () => {
                await onRefresh()
                setStep(2)
              }}
            />
            <p>
              <button className="link" onClick={() => setStep(2)}>
                Skip, use one-time codes instead
              </button>
            </p>
          </>
        )}
      </section>
    )
  }

  return (
    <section className="card">
      <h2>Step 2 of 2: Location</h2>
      <p>This is optional and can be changed later in Settings.</p>
      <ConsentBoxes consent={consent} onChange={setConsent} />
      <button onClick={() => onDone(consent)}>Finish sign-up</button>
    </section>
  )
}
