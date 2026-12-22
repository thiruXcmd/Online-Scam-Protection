// FAKE DECISION used by the Pay screen until the engine (E4) exists. The real
// Python modules are tried out through backend.js (Test lab tab).
import { KNOWN_RECEIVERS, LIMITS, USER } from './dummyData'

// Later: POST /decide. These hand-written points are NOT the real ML model.
export async function decide(payment, settings) {
  let risk = 0.05
  const reasons = []
  const add = (points, reason) => {
    risk += points
    reasons.push(reason)
  }

  if (!KNOWN_RECEIVERS.includes(payment.receiver)) add(0.25, 'New receiver')
  if (payment.amount > 5000) add(0.2, 'Amount higher than usual')
  if (payment.amount > 20000) add(0.25, 'Very large amount')

  const travelling = settings.travelMode && payment.date >= settings.from && payment.date <= settings.to
  if (payment.city !== USER.homeCity && !travelling) add(0.25, 'Away from your usual city')

  if (payment.fromWarnedLink) add(LIMITS.warnedLinkBoost, 'Came from a warned link')

  risk = Math.min(risk, 0.99)
  let action = 'otp' // medium risk: ask for a one-time code
  if (risk < LIMITS.approve) action = 'approve'
  if (risk > LIMITS.block) action = 'block'
  return { risk, action, reasons }
}
