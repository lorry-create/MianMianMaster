const DB_NAME = 'MianMianVoiceAudioDB'
const STORE_NAME = 'voice_clips'
const DB_VERSION = 1

function openAudioDB(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, DB_VERSION)
    req.onupgradeneeded = () => {
      const db = req.result
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        db.createObjectStore(STORE_NAME, { keyPath: 'id' })
      }
    }
    req.onsuccess = () => resolve(req.result)
    req.onerror = () => reject(req.error)
  })
}

export async function saveAudioLocally(sessionId: number | string, blob: Blob): Promise<string> {
  const db = await openAudioDB()
  const id = `audio_${sessionId}_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, 'readwrite')
    tx.objectStore(STORE_NAME).put({ id, sessionId: String(sessionId), blob, createdAt: Date.now() })
    tx.oncomplete = () => resolve(id)
    tx.onerror = () => reject(tx.error)
  })
}

export async function getAudioUrl(audioId: string): Promise<string | null> {
  try {
    const db = await openAudioDB()
    return await new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readonly')
      const req = tx.objectStore(STORE_NAME).get(audioId)
      req.onsuccess = () => {
        const record = req.result
        if (record?.blob) {
          resolve(URL.createObjectURL(record.blob))
        } else {
          resolve(null)
        }
      }
      req.onerror = () => reject(req.error)
    })
  } catch {
    return null
  }
}
