// Sign-up: welcome, then the face check (can be skipped), then the location choice.
import { ShieldCheck } from 'lucide-react'
import { useState } from 'react'
import ConsentBoxes from './ConsentBoxes'
import EnrollCamera from './EnrollCamera'
import FaceConsent from './FaceConsent'

export default function SignUp({ enrolled, onRefresh, onDone }) {
  const [step, setStep] = useState(0)
  const [location, setLocation] = useState(false)

  if (step === 0) {
    return (
      <div className="screen centered welcome">
        <ShieldCheck />
        <h1>Every payment is checked before your money moves</h1>
        <p>SafePay looks for scam links, unusual payments and strangers using your phone.</p>
        <button className="wide" onClick={() => setStep(1)}>
          Get started
        </button>
        <p>Student prototype with dummy money. Do not enter real bank details.</p>
      </div>
    )
  }

  if (step === 1) {
    return (
      <div className="screen">
        <p className="muted">Step 1 of 2</p>
        <h1>Face check</h1>
        {enrolled ? (
          <>
            <p>Your face is already set up on this computer. You can replace or delete it in your profile.</p>
            <button className="wide" onClick={() => setStep(2)}>
              Continue
            </button>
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
            <button className="link" onClick={() => setStep(2)}>
              Skip, use one-time codes instead
            </button>
          </>
        )}
      </div>
    )
  }

  return (
    <div className="screen">
      <p className="muted">Step 2 of 2</p>
      <h1>Location</h1>
      <p>This helps to notice a payment from a place you never go to. It is optional, and you can change it later in your profile.</p>
      <ConsentBoxes location={location} onChange={setLocation} />
      <button className="wide" onClick={() => onDone(location)}>
        Finish sign-up
      </button>
    </div>
  )
}
