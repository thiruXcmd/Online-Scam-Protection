// Real face enrollment: the user takes 3 pictures, the backend turns them into
// one encrypted embedding. The pictures are not saved anywhere.
import { useEffect, useRef, useState } from 'react'
import { send } from '../backend'
import { startCamera, stopCamera, takePicture } from '../camera'

const NEEDED = 3

export default function EnrollCamera({ onDone }) {
  const video = useRef(null)
  const pictures = useRef([])
  const [on, setOn] = useState(false)
  const [count, setCount] = useState(0)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')

  useEffect(() => {
    const element = video.current
    return () => stopCamera(element)
  }, [])

  async function open() {
    pictures.current = []
    setCount(0)
    setMessage('')
    try {
      await startCamera(video.current)
      setOn(true)
    } catch (problem) {
      setMessage(`Camera not available: ${problem.message}`)
    }
  }

  function close() {
    stopCamera(video.current)
    pictures.current = []
    setOn(false)
  }

  async function take() {
    pictures.current.push(await takePicture(video.current))
    setCount(pictures.current.length)
    if (pictures.current.length < NEEDED) return

    const form = new FormData()
    pictures.current.forEach((picture, i) => form.append('pictures', picture, `${i}.jpg`))
    close()
    setBusy(true)
    setMessage('Checking the pictures. The first time can take a minute.')
    try {
      const reply = await send('enroll-face', form)
      setMessage(reply.message)
      if (reply.ok) onDone?.()
    } catch (problem) {
      setMessage(problem.message)
    }
    setBusy(false)
  }

  return (
    <div>
      <video ref={video} className="camera" muted playsInline hidden={!on} />
      {message && <p className="notice">{message}</p>}
      {on ? (
        <div className="row">
          <button type="button" onClick={take}>
            Take picture {Math.min(count + 1, NEEDED)} of {NEEDED}
          </button>
          <button type="button" className="secondary" onClick={close}>
            Cancel
          </button>
        </div>
      ) : (
        <button type="button" onClick={open} disabled={busy}>
          Turn camera on
        </button>
      )}
    </div>
  )
}
