/**
 * Client utilities — migrated from Electron native dialogs to web APIs.
 * Replaces: src/renderer/src/client/index.js (Electron file dialogs)
 */

export const Client = {
  file: {
    /**
     * Open a file picker dialog (web version).
     * Returns a File object instead of a file path.
     */
    selectFile(accept = '*') {
      return new Promise((resolve) => {
        const input = document.createElement('input')
        input.type = 'file'
        input.accept = accept
        input.onchange = (e) => {
          const file = e.target.files[0]
          resolve(file || null)
        }
        input.click()
      })
    },

    selectImage() {
      return Client.file.selectFile('image/jpeg,image/png')
    },

    selectVideo() {
      return Client.file.selectFile('video/mp4,video/quicktime')
    },

    selectAudio() {
      return Client.file.selectFile('audio/mpeg,audio/wav,audio/flac,audio/mp4')
    },

    /**
     * Trigger a file download (replaces Electron save dialog).
     */
    saveFile(url, filename) {
      const a = document.createElement('a')
      a.href = url
      a.download = filename || 'download'
      document.body.appendChild(a)
      a.click()
      document.body.removeChild(a)
    },

    /**
     * Get video info using HTML5 video element (replaces ffprobe).
     */
    getVideoInfo(file) {
      return new Promise((resolve) => {
        const video = document.createElement('video')
        video.preload = 'metadata'
        video.onloadedmetadata = () => {
          URL.revokeObjectURL(video.src)
          resolve({
            isOK: true,
            name: file.name,
            duration: video.duration,
            width: video.videoWidth,
            height: video.videoHeight,
          })
        }
        video.onerror = () => {
          resolve({ isOK: false, msg: 'Failed to load video metadata' })
        }
        video.src = URL.createObjectURL(file)
      })
    },

    /**
     * Get audio info using HTML5 audio element (replaces ffprobe).
     */
    getAudioInfo(file) {
      return new Promise((resolve) => {
        const audio = document.createElement('audio')
        audio.preload = 'metadata'
        audio.onloadedmetadata = () => {
          URL.revokeObjectURL(audio.src)
          resolve({
            isOK: true,
            name: file.name,
            duration: audio.duration,
          })
        }
        audio.onerror = () => {
          resolve({ isOK: false, msg: 'Failed to load audio metadata' })
        }
        audio.src = URL.createObjectURL(file)
      })
    },
  },

  app: {
    // Window controls are no longer needed in web version
    minimize() {},
    maximize() {},
    close() {},
    isMaximized() { return false },
    openLog() {
      console.log('Logs are available in the browser console')
    },
  },
}
