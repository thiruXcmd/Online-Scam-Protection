// The three main places of the app.
import { House, ReceiptText, UserRound } from 'lucide-react'

const PLACES = [
  ['home', 'Home', House],
  ['history', 'History', ReceiptText],
  ['profile', 'Profile', UserRound],
]

export default function BottomBar({ current, onGo }) {
  return (
    <nav className="bottombar">
      {PLACES.map(([name, label, Icon]) => (
        <button key={name} aria-current={current === name ? 'page' : undefined} onClick={() => onGo(name)}>
          <Icon />
          {label}
        </button>
      ))}
    </nav>
  )
}
