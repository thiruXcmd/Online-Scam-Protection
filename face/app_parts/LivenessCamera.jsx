// Real liveness check: sends camera pictures one by one to the backend, which
// says what to do next (blink, turn) and finally pass or fail.
import { useEffect, useRef, useState } from 'react'
import { send } from '../backend'
import { startCamera, stopCamera, takePicture } from '../camera'

export default function LivenessCamera({ onStart, onResult }) {
  const video = useRef(null)
  const run = useRef(0) // changes when a check is stopped, so the old loop ends
  const [running, setRunning] = useState(false)
  const [status, setStatus] = useState(null)
  const [error, setError] = useState('')

  function stop() {
    run.current += 1
    stopCamera(video.current)
    setRunning(false)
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
    setError('')
    setStatus(null)
    setRunning(true)
    onStart?.()
    try {
      const { id, prompt } = await send('liveness/start')
      setStatus({ prompt })
      const element = video.current
      await startCamera(element)
      // Stopped while the browser was still asking for permission.
      if (mine !== run.current) return stopCamera(element)
      while (mine === run.current) {
        // Never keep the camera on when the user cannot see it (e.g. another tab).
        if (video.current.offsetParent === null) break
        const reply = await send(`liveness/${id}/frame`, await takePicture(video.current))
        if (mine !== run.current) return
        setStatus(reply)
        if (reply.result !== null) {
          stop()
          onResult?.(reply.result, id)
          return
        }
      }
      if (mine === run.current) stop()
    } catch (problem) {
      if (mine !== run.current) return
      setError(problem.message)
      stop()
    }
  }

  return (
    <div>
      <video ref={video} className="camera" muted playsInline hidden={!running} />
      {status && <p className="prompt">{status.prompt}</p>}
      {status?.eyes !== undefined && (
        <p className="muted">
          Eyes closed to {Math.round(status.eyes * 100)}% of normal. Nose pop-out {status.popout}. Nose position{' '}
          {status.nose[0]} to {status.nose[1]}.
        </p>
      )}
      {status?.spoof && (
        <p className="muted">
          {status.spoof.length === 0
            ? 'Anti-spoof model (on trial): no picture it could judge.'
            : `Anti-spoof model (on trial): ${status.spoof.filter((s) => s > 0).length} of ${status.spoof.length} pictures look real.`}
        </p>
      )}
      {error && <p className="notice">{error}</p>}
      {running ? (
        <button type="button" className="secondary" onClick={stop}>
          Stop camera
        </button>
      ) : (
        <button type="button" onClick={start}>
          Start liveness check
        </button>
      )}
    </div>
  )
}
