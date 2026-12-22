// TEMPORARY testing aid: after each liveness try, say what was in front of the
// camera and the backend saves the result (face/app_parts/liveness_log.py).
import { useEffect, useState } from 'react'
import { send } from '../backend'
import LivenessCamera from './LivenessCamera'

const KINDS = ['live person', 'printed photo', 'screen replay']

export default function LivenessLog() {
  const [finished, setFinished] = useState(null) // id of the try waiting to be saved
  const [rows, setRows] = useState([])
  const [message, setMessage] = useState('')

  useEffect(() => {
    fetch('/api/liveness/log')
      .then((response) => response.json())
      .then(setRows)
      .catch(() => {}) // backend not running: the camera shows that message itself
  }, [])

  async function save(kind) {
    try {
      setRows(await send(`liveness/${finished}/log`, { kind }))
      setFinished(null)
      setMessage(`Saved as ${kind}.`)
    } catch (problem) {
      setMessage(problem.message)
    }
  }

  return (
    <>
      <LivenessCamera
        onStart={() => {
          setFinished(null)
          setMessage('')
        }}
        onResult={(passed, id) => setFinished(id)}
      />
      {finished && (
        <>
          <p>What was in front of the camera? Picking one saves this try.</p>
          <div className="row">
            {KINDS.map((kind) => (
              <button type="button" className="secondary" key={kind} onClick={() => save(kind)}>
                {kind}
              </button>
            ))}
          </div>
        </>
      )}
      {message && <p className="notice">{message}</p>}
      {rows.length > 0 && (
        <table>
          <thead>
            <tr>
              <th>Shown to camera</th>
              <th>Tries</th>
              <th>Passed blink/turn</th>
              <th>Model said real</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.kind}>
                <td>{row.kind}</td>
                <td>{row.tries}</td>
                <td>{row.passed}</td>
                <td>
                  {row.real} of {row.judged}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </>
  )
}
