import { useState } from 'react'
import { Link, useNavigate, useSearchParams  } from 'react-router-dom'
import api from '../services/api'

export default function LoginPage() {
  const [email, setEmail] = useState('')
  const [senha, setSenha] = useState('')
  const [erro, setErro] = useState('')
  const [carregando, setCarregando] = useState(false)
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const sessaoExpirada = searchParams.get('session_expired') === '1'

  const handleSubmit = async (e) => {
    e.preventDefault()
    setErro('')
    setCarregando(true)
    try {
      const resp = await api.post('/auth/login', { email, senha })
      localStorage.setItem('access_token', resp.data.access_token)

      const meResp = await api.get('/auth/me')
      localStorage.setItem('user_profile', JSON.stringify(meResp.data))

      navigate('/')
    } catch (err) {
      setErro(err.response?.data?.detail || 'Erro ao realizar login')
    } finally {
      setCarregando(false)
    }
  }

  return (
    <div className="container mt-5" style={{ maxWidth: '400px' }}>
      <div className="card shadow-sm p-4 border-0">
        <h3 className="mb-3 text-center fw-bold">Entrar</h3>
        {sessaoExpirada && (
          <div className="alert alert-warning small">
            Sua sessão expirou ou requer autenticação. Faça login novamente.
          </div>
        )}
        {erro && <div className="alert alert-danger">{erro}</div>}
        <form onSubmit={handleSubmit}>
          <div className="mb-3">
            <label htmlFor="login-email" className="form-label">E-mail</label>
            <input
              id="login-email"
              type="email"
              className="form-control"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </div>
          <div className="mb-3">
            <label htmlFor="login-senha" className="form-label">Senha</label>
            <input
              id="login-senha"
              type="password"
              className="form-control"
              value={senha}
              onChange={(e) => setSenha(e.target.value)}
              required
            />
          </div>
          <button type="submit" className="btn btn-primary w-100" disabled={carregando}>
            {carregando ? 'Entrando...' : 'Acessar'}
          </button>
        </form>
        <p className="mt-3 text-center small">
          Não tem conta? <Link to="/register">Cadastre-se aqui</Link>
        </p>
      </div>
    </div>
  )
}