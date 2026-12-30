const LIMIT = 4 * 1024 * 1024
const LONG_SIDE = 2000

/** A phone photo is often over the upload limit, so it is made smaller here first. */
async function shrunk(file: File): Promise<Blob> {
  if (file.size <= LIMIT || !file.type.startsWith('image/')) return file
  const image = await createImageBitmap(file)
  const scale = Math.min(1, LONG_SIDE / Math.max(image.width, image.height))
  const canvas = document.createElement('canvas')
  canvas.width = Math.round(image.width * scale)
  canvas.height = Math.round(image.height * scale)
  canvas.getContext('2d')!.drawImage(image, 0, 0, canvas.width, canvas.height)
  return new Promise((resolve) => canvas.toBlob((blob) => resolve(blob ?? file), 'image/jpeg', 0.85))
}

/** The file as base64, without the data-URL prefix. */
export async function readReportFile(file: File): Promise<string> {
  const blob = await shrunk(file)
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(String(reader.result).split(',')[1] ?? '')
    reader.onerror = () => reject(reader.error)
    reader.readAsDataURL(blob)
  })
}
