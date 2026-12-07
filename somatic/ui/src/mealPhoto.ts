/** Prepare a camera image for a small gateway request and omit camera metadata. */
export async function prepareMealPhoto(file: File): Promise<string> {
  if (file.size > 40 * 1024 * 1024) throw new Error('Choose a photo smaller than 40 MB.')
  const url = URL.createObjectURL(file)
  try {
    const img = new Image()
    img.src = url
    await img.decode()
    const scale = Math.min(1, 1500 / Math.max(img.naturalWidth, img.naturalHeight))
    const canvas = document.createElement('canvas')
    canvas.width = Math.max(1, Math.round(img.naturalWidth * scale))
    canvas.height = Math.max(1, Math.round(img.naturalHeight * scale))
    const context = canvas.getContext('2d')
    if (!context) throw new Error()
    context.fillStyle = '#fff'
    context.fillRect(0, 0, canvas.width, canvas.height)
    context.drawImage(img, 0, 0, canvas.width, canvas.height)
    return canvas.toDataURL('image/jpeg', 0.8)
  } catch {
    throw new Error('This photo could not be opened. Try a JPEG or PNG, or choose foods manually.')
  } finally {
    URL.revokeObjectURL(url)
  }
}

