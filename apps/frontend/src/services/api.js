import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1',
  timeout: 10000,
})


api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})


api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401) {
      localStorage.removeItem('access_token')
      localStorage.removeItem('user_profile')
      if (window.location.pathname !== '/login') {
        // ── SPRINT 11: Aviso de sessão expirada antes do redirect ──
        window.alert(
          '⚠️ Sua sessão expirou ou você não está autenticado.\n\nVocê será redirecionado para a página de login.'
        )
        window.location.href = '/login'
      }
    }
    return Promise.reject(error)
  }
)
-----+
export default api