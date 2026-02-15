/**
 * API functions — migrated from Electron IPC to HTTP REST calls.
 * Each function maps 1:1 to the original IPC calls in src/renderer/src/api/index.js
 *
 * NOTE: All collection endpoints use trailing slashes to match FastAPI router patterns.
 */

import http from './http'

// ============================================================
// Video APIs (replaces window.electron.ipcRenderer.invoke('video/...'))
// ============================================================

export function videoPage({ page = 1, pageSize = 20, name = '' }) {
  return http.get('/videos/', { params: { page, page_size: pageSize, name } })
}

export function findVideo(id) {
  return http.get(`/videos/${id}`)
}

export function removeVideo(id) {
  return http.delete(`/videos/${id}`)
}

export function saveVideo(video) {
  return http.post('/videos/', video)
}

export function makeVideo(id) {
  return http.post(`/videos/${id}/synthesize`)
}

export function exportVideo(id) {
  // Returns a download URL instead of local file copy
  return `/api/v1/videos/${id}/download`
}

export function modifyVideo(video) {
  return http.patch(`/videos/${video.id}`, video)
}

export function countVideo(name = '') {
  return http.get('/videos/count', { params: { name } }).then(res => res.count)
}

// ============================================================
// Model APIs (replaces window.electron.ipcRenderer.invoke('model/...'))
// ============================================================

export function modelPage({ page = 1, pageSize = 20, name = '' }) {
  return http.get('/models/', { params: { page, page_size: pageSize, name } })
}

export function findModel(id) {
  return http.get(`/models/${id}`)
}

export function addModel({ name, videoFile }) {
  const formData = new FormData()
  formData.append('name', name)
  formData.append('video', videoFile)
  return http.post('/models/', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 0, // No timeout for large uploads
  })
}

export function countModel(name = '') {
  return http.get('/models/count', { params: { name } }).then(res => res.count)
}

export function removeModel(id) {
  return http.delete(`/models/${id}`)
}

// ============================================================
// Context APIs (replaced by user preferences in backend)
// ============================================================

export function getContext(key) {
  // Context is now managed via user preferences or localStorage
  return Promise.resolve({ val: localStorage.getItem(key) })
}

export function saveContext(key, val) {
  localStorage.setItem(key, val)
  return Promise.resolve({ success: true })
}

// ============================================================
// Voice APIs (replaces window.electron.ipcRenderer.invoke('voice/...'))
// ============================================================

export function audition(voiceId, text, externalVoiceId = null) {
  return http.post('/voices/audition', {
    voice_id: voiceId,
    text,
    external_voice_id: externalVoiceId
  }, {
    responseType: 'blob',
  })
}

export function elevenLabsVoices() {
  return http.get('/voices/elevenlabs').then(res => res.voices)
}

// ============================================================
// Auth APIs (new for SaaS)
// ============================================================

export function login(email, password) {
  return http.post('/auth/login', { email, password })
}

export function register(email, username, password) {
  return http.post('/auth/register', { email, username, password })
}

export function refreshToken(refreshToken) {
  return http.post('/auth/refresh', { refresh_token: refreshToken })
}

export function getMe() {
  return http.get('/auth/me')
}
