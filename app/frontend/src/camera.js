// Small helpers for the browser camera. The camera is only switched on after the
// user presses a button, and is switched off as soon as the job is done.
export async function startCamera(video) {
  const stream = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480 }, audio: false })
  // The screen was closed while the browser was asking for permission.
  if (!video.isConnected) return stream.getTracks().forEach((track) => track.stop())
  video.srcObject = stream
  await video.play()
}

export function stopCamera(video) {
  video?.srcObject?.getTracks().forEach((track) => track.stop())
  if (video) video.srcObject = null
}

// One still picture as JPEG. Not mirrored (only the preview on screen is).
export function takePicture(video) {
  const canvas = document.createElement('canvas')
  canvas.width = video.videoWidth
  canvas.height = video.videoHeight
  canvas.getContext('2d').drawImage(video, 0, 0)
  return new Promise((done) => canvas.toBlob(done, 'image/jpeg', 0.9))
}

// Wait until the camera has a new picture, so the same one is rarely sent twice. We never wait
// longer than 40 ms: a hidden video announces no new pictures, and waiting long could miss a blink.
export function nextFrame(video) {
  return new Promise((done) => {
    video.requestVideoFrameCallback(done)
    setTimeout(done, 40)
  })
}
