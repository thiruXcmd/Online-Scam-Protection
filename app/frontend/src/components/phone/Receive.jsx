// The user's own QR code. Only for showing: nobody can really send money in this demo.
import { ME } from '../../dummyData'
import TopBar from './TopBar'

export default function Receive({ onBack }) {
  const code = `safepay://pay?pa=${ME.id}&pn=${encodeURIComponent(ME.name)}`
  return (
    <div className="screen">
      <TopBar title="My QR" onBack={onBack} />
      <div className="centered-block">
        <img className="qr" src={`/api/qr?text=${encodeURIComponent(code)}`} alt={`QR code for ${ME.id}`} />
        <p className="big">{ME.name}</p>
        <p className="muted">{ME.id}</p>
      </div>
      <p className="notice">
        Others scan this to pay you. You never have to scan a code or type your PIN to receive money. If someone asks
        for that, it is a scam.
      </p>
      <p className="muted">Demo: the code is real and this app can scan it, but no money can arrive.</p>
    </div>
  )
}
