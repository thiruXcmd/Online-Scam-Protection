// ALL DATA IN THIS FILE IS FAKE. It exists only so the screens can be shown
// before the real Python engine is connected (story E5-S0).

export const USER = { name: 'Demo User', balance: 50000, homeCity: 'Chennai' }

export const KNOWN_RECEIVERS = ['amma@demobank', 'grocer@demobank', 'rent@demobank']

export const CITIES = ['Chennai', 'Bengaluru', 'Delhi', 'Dubai']

// Limits for the FAKE scores in api.js only. The real ones are in engine/config.py.
export const LIMITS = { approve: 0.3, block: 0.7, warnedLinkBoost: 0.2 }

// Made-up links. ".example" addresses do not exist, and the app never opens them.
export const MESSAGES = [
  { id: 1, from: 'Friend', text: 'Photos from the trip', link: 'https://photos.example/trip', verdict: 'open' },
  { id: 2, from: 'Unknown', text: 'You won a cashback! Claim now', link: 'http://cashback-offer.example/claim', verdict: 'warn' },
  { id: 3, from: 'Unknown', text: 'Your account is locked. Verify', link: 'http://192.0.2.10/demobank-login', verdict: 'block' },
]

export const OTP = '123456' // the real system would send a new code each time

// Past decisions shown on the dashboard. "day" is the date of the payment.
export const PAST_LOG = [
  { day: '16 Dec', receiver: 'grocer@demobank', amount: 640, risk: 0.06, outcome: 'Approved' },
  { day: '16 Dec', receiver: 'amma@demobank', amount: 2000, risk: 0.08, outcome: 'Approved' },
  { day: '17 Dec', receiver: 'newshop@demobank', amount: 7500, risk: 0.46, outcome: 'Approved after one-time code' },
  { day: '18 Dec', receiver: 'unknown77@demobank', amount: 38000, risk: 0.91, outcome: 'Blocked' },
  { day: '18 Dec', receiver: 'grocer@demobank', amount: 410, risk: 0.05, outcome: 'Approved' },
  { day: '19 Dec', receiver: 'rent@demobank', amount: 12000, risk: 0.18, outcome: 'Approved' },
  { day: '20 Dec', receiver: 'hotel.dubai@demobank', amount: 22000, risk: 0.78, outcome: 'Approved after "It was me"' },
  { day: '21 Dec', receiver: 'prize.claim@demobank', amount: 9000, risk: 0.64, outcome: 'Held after wrong code' },
  { day: '22 Dec', receiver: 'amma@demobank', amount: 1500, risk: 0.07, outcome: 'Approved' },
]
