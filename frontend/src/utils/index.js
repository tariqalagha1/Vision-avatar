/**
 * Utility functions — migrated from Electron to web.
 * Adapted file:// protocol helpers for web URLs.
 * Replaces: src/renderer/src/utils/index.js
 */

import dayjs from 'dayjs'

export const handleShowMenu = (path) => {
  const MenuList = ['/video/edit', '/login', '/register']
  if (MenuList.find((item) => path.includes(item))) {
    return true
  } else {
    return false
  }
}

/**
 * URL helper — in web mode, files are served via HTTP from the backend.
 * The addFileProtocol/delFileProtocol methods are adapted for web URLs.
 * In Electron, this converted local paths to file:// URLs.
 * In SaaS, URLs are already HTTP URLs from the storage backend.
 */
export const localUrl = {
  addFileProtocol(url) {
    // In web mode, URLs are already HTTP URLs — return as-is
    if (!url) return url
    // If it's already a full URL (including blob URLs for local previews), return as-is
    if (url.startsWith('http://') || url.startsWith('https://') || url.startsWith('blob:') || url.startsWith('/')) {
      return url
    }
    // Otherwise, prefix with the storage path to serve from backend
    return `/storage/${url}`
  },

  delFileProtocol(url) {
    // In web mode, just return the URL as-is
    return url
  }
}

export const wait = (time = 0) => {
  return new Promise((resolve) => {
    setTimeout(resolve, time * 1000)
  })
}

export const formatDate = (time = new Date(), pattern = 'YYYY-MM-DD HH:mm:ss') => {
  return dayjs(time).format(pattern)
}

export const millisecondsToTime = (milliseconds) => {
  const totalSeconds = Math.floor(milliseconds / 1000)
  const hours = Math.floor(totalSeconds / 3600)
  const remainingSecondsAfterHours = totalSeconds % 3600
  const minutes = Math.floor(remainingSecondsAfterHours / 60)
  const seconds = remainingSecondsAfterHours % 60
  const formattedHours = String(hours).padStart(2, '0')
  const formattedMinutes = String(minutes).padStart(2, '0')
  const formattedSeconds = String(seconds).padStart(2, '0')
  return `${formattedHours}:${formattedMinutes}:${formattedSeconds}`
}

export const getUniqueId = () => {
  return Date.now() + Math.random().toString(36).substring(2, 15)
}
