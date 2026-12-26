// One place to try each real Python module by itself. Add new tests here.
import LinkTest from './LinkTest'
import ScoreTest from './ScoreTest'

export default function TestLab() {
  return (
    <>
      <p className="muted">Try one part of the engine by itself. Nothing here is saved.</p>
      <LinkTest />
      <ScoreTest />
    </>
  )
}
