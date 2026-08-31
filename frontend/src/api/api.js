import axios from 'axios'

const api = axios.create({
  baseURL: 'http://127.0.0.1:8000',
})

function getErrorMessage(error, fallbackMessage) {
  const detail = error.response?.data?.detail

  if (typeof detail === 'string') {
    return detail
  }

  return error.message || fallbackMessage
}

export async function getHealth() {
  try {
    const response = await api.get('/health')
    return response.data
  } catch (error) {
    throw new Error(`Unable to retrieve backend health: ${getErrorMessage(error, 'Request failed')}`, { cause: error })
  }
}

export async function getStats() {
  try {
    const response = await api.get('/stats')
    return response.data
  } catch (error) {
    throw new Error(`Unable to retrieve statistics: ${getErrorMessage(error, 'Request failed')}`, { cause: error })
  }
}

export async function getSessions(params = {}) {
  try {
    const response = await api.get('/sessions', {
      params: {
        limit: params.limit,
        offset: params.offset,
        predicted_class: params.predicted_class,
        is_threat: params.is_threat,
      },
    })
    return response.data
  } catch (error) {
    throw new Error(`Unable to retrieve sessions: ${getErrorMessage(error, 'Request failed')}`, { cause: error })
  }
}

export async function getSession(id) {
  try {
    const response = await api.get(`/sessions/${encodeURIComponent(id)}`)
    return response.data
  } catch (error) {
    throw new Error(`Unable to retrieve session ${id}: ${getErrorMessage(error, 'Request failed')}`, { cause: error })
  }
}

export async function runBB84Demo({ nBits, evePresent, seed }) {
  try {
    const response = await api.post('/demo/bb84', {
      n_bits: nBits,
      eve_present: evePresent,
      seed: seed ?? null,
    })
    return response.data
  } catch (error) {
    throw new Error(`Unable to run BB84 demo: ${getErrorMessage(error, 'Request failed')}`, { cause: error })
  }
}
