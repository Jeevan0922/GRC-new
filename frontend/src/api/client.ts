import axios from 'axios'

const api = axios.create({ baseURL: '/', withCredentials: true })

// Token stored in sessionStorage so it survives page navigation
let _accessToken: string | null = sessionStorage.getItem('access_token')

export const setToken  = (t: string) => { _accessToken = t; sessionStorage.setItem('access_token', t) }
export const clearToken = () => { _accessToken = null; sessionStorage.removeItem('access_token') }
export const getToken  = () => _accessToken || sessionStorage.getItem('access_token')

api.interceptors.request.use(config => {
  if (_accessToken) config.headers.Authorization = `Bearer ${_accessToken}`
  return config
})

// Auto-refresh on 401
let _refreshing = false
let _queue: Array<(token: string) => void> = []

api.interceptors.response.use(
  res => res,
  async err => {
    const original = err.config
    if (err.response?.status === 401 && !original._retry) {
      if (_refreshing) {
        return new Promise(resolve => {
          _queue.push((token: string) => {
            original.headers.Authorization = `Bearer ${token}`
            resolve(api(original))
          })
        })
      }
      original._retry = true
      _refreshing = true
      try {
        const res = await axios.post('/auth/refresh', {}, { withCredentials: true })
        const newToken = res.data.access_token
        setToken(newToken)
        _queue.forEach(cb => cb(newToken))
        _queue = []
        original.headers.Authorization = `Bearer ${newToken}`
        return api(original)
      } catch {
        clearToken()
        window.location.href = '/login'
      } finally {
        _refreshing = false
      }
    }
    return Promise.reject(err)
  }
)

export default api
