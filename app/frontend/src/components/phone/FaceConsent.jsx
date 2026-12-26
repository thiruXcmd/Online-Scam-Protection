// What the user agrees to before the camera turns on. Used by sign-up and settings.
// The same facts as CONSENT_TEXT in face/enroll.py; change both together.
export default function FaceConsent() {
  return (
    <ul>
      <li>The camera takes 5 pictures of your face, each when you press the button.</li>
      <li>They are turned into numbers that describe your face. Only these are saved, encrypted.</li>
      <li>The pictures themselves are never saved.</li>
      <li>When a payment looks risky, the camera turns on again after you press a button, to check it is you.</li>
      <li>
        Everything runs on this computer. One library (Google's MediaPipe, used for the blink and head-turn check)
        sends usage statistics to Google, but not your pictures.
      </li>
      <li>You can delete your face data at any time in your profile.</li>
    </ul>
  )
}
