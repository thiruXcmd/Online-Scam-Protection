// The user's page: protection, privacy, face data and travel mode.
import { ME } from '../../dummyData'
import Avatar from './Avatar'
import ConsentBoxes from './ConsentBoxes'
import FaceSettings from './FaceSettings'
import TravelMode from './TravelMode'

export default function Profile({ bank, choices, onChange, onRefresh }) {
  return (
    <div className="screen">
      <div className="heading left">
        <Avatar person={ME} large />
        <div>
          <h1>{ME.name}</h1>
          <p className="muted">{ME.id}</p>
        </div>
      </div>
      <section className="card">
        <h2>Active Protection</h2>
        <label className="check">
          <input
            type="checkbox"
            checked={choices.activeProtection}
            onChange={(e) => onChange({ activeProtection: e.target.checked })}
          />
          <span>Scan every link I tap in this app. Links in other apps are not seen.</span>
        </label>
        {!choices.activeProtection && (
          <p className="notice">
            Links now open without a check, and a payment after a bad link is not checked harder. Be careful if someone
            asked you to turn this off: scammers do that.
          </p>
        )}
      </section>
      <FaceSettings enrolled={bank.face_enrolled} onRefresh={onRefresh} />
      <TravelMode travel={bank.travel} onRefresh={onRefresh} />
      <section className="card">
        <h2>Privacy</h2>
        <ConsentBoxes location={choices.location} onChange={(location) => onChange({ location })} />
      </section>
    </div>
  )
}
