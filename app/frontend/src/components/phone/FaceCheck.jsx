// The face check of a waiting payment. The browser sends camera pictures one by one; the
// backend says what to do next (blink, turn) and, at the end, what happens to the payment.
import { useEffect, useRef, useState } from 'react'
import { send } from '../../backend'
import { nextFrame, startCamera, stopCamera, takePicture } from '../../camera'

export default function FaceCheck({ payment, busy, onUpdate, onSkip }) {
  const video = useRef(null)
  const run = useRef(0) // changes when a check is stopped, so the old loop ends
  const [running, setRunning] = useState(false)
  const [prompt, setPrompt] = useState('')
  const [error, setError] = useState('')

  function stop() {
    run.current += 1
    stopCamera(video.current)
    setRunning(false)
    setPrompt('')
  }

  // Switch the camera off if this part of the screen is removed.
  useEffect(() => {
    const element = video.current
    return () => {
      run.current += 1
      stopCamera(element)
    }
  }, [])

  async function start() {
    const mine = ++run.current
    const element = video.current
    setError('')
    setRunning(true)
    setPrompt('Getting ready. The first time takes a few seconds.')
    try {
      // The camera comes first, so that a missing camera does not use up a try.
      await startCamera(element)
      if (mine !== run.current) return stopCamera(element)
      const { session, prompt: first, payment: now } = await send('verify-face/start', { id: payment.id })
      if (mine !== run.current) return
      onUpdate(now) // an earlier check that was stopped half way may have cost a try
      if (!session) return stop()
      setPrompt(first)
      while (mine === run.current) {
        await nextFrame(element)
        // Never keep the camera on when the user cannot see it (on small screens, the bank side).
        if (element.offsetParent === null) return stop()
        const reply = await send(`verify-face/${session}/picture`, await takePicture(element))
        if (mine !== run.current) return
        if (reply.payment) {
          stop()
          return onUpdate(reply.payment)
        }
        setPrompt(reply.prompt)
      }
    } catch (problem) {
      if (mine !== run.current) return
      stop()
      setError(problem.message)
    }
  }

  const blocked = payment.action === 'block'
  return (
    <>
      <h1>Check it is you</h1>
      <p>
        Start the camera, look straight at it and do what it asks. Your face is compared with the one you set up.
        No picture is saved.
      </p>
      {payment.message && payment.message !== payment.reason && !running && <p className="notice">{payment.message}</p>}
      {prompt && (
        <p className="prompt" role="status">
          {prompt}
        </p>
      )}
      <video ref={video} className="camera" muted playsInline hidden={!running} />
      {error && <p className="notice">{error}</p>}
      <div className="row">
        <button type="button" onClick={start} disabled={busy || running}>
          Start face check (tries left: {payment.tries_left})
        </button>
        {!blocked && (
          <button type="button" className="secondary" onClick={onSkip} disabled={busy}>
            Use a one-time code instead
          </button>
        )}
      </div>
      <p className="muted">
        Stopping after the camera has asked you to do something counts as a failed try.
        {blocked && ' A blocked payment always needs the face check. Without a camera you can only cancel it.'}
      </p>
    </>
  )
}
