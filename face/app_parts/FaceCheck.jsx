// Face check with 3 tries, then OTP, then a temporary hold.
// The camera runs the real liveness check; two buttons can also stand in for it.
// The face is NOT matched with the enrolled one yet (E3-S3).
import { useState } from 'react'
import OtpForm from './OtpForm'
import LivenessCamera from './LivenessCamera'

const TRIES = 3

export default function FaceCheck({ onPass, onHold }) {
  const [failed, setFailed] = useState(0)

  if (failed >= TRIES) {
    return (
      <>
        <h2>Use a one-time code instead</h2>
        <OtpForm onPass={onPass} onFail={onHold} />
      </>
    )
  }

  return (
    <>
      <h2>Check it is you</h2>
      <p>Start the camera, then blink and turn your head when asked.</p>
      {failed > 0 && (
        <p className="notice">
          That did not work. Find better light and keep your face in view. Tries left: {TRIES - failed}
        </p>
      )}
      <LivenessCamera onResult={(passed) => (passed ? onPass() : setFailed((n) => n + 1))} />
      <p className="muted">Without a camera:</p>
      <div className="row">
        <button onClick={onPass}>Simulate pass</button>
        <button className="secondary" onClick={() => setFailed(failed + 1)}>
          Simulate fail
        </button>
      </div>
    </>
  )
}
