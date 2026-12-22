// One place to try each real Python module by itself. Add new tests here.
import LinkTest from './LinkTest'
import ScoreTest from './ScoreTest'

export default function TestLab() {
  return (
    <>
      <p className="muted">These use the real Python code. Start the backend first: python -m app.server</p>
      <LinkTest />
      <ScoreTest />
    </>
  )
}
