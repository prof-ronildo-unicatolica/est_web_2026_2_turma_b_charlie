import { useCallback, useEffect, useState } from 'react'
import { hotelService, tarifaTemporadaService } from '../../services/catalogo'

export default function AdminTarifasPage() {
  const [hoteis, setHoteis] = useState([])
  const [hotelSelecionado, setHotelSelecionado] = useState('')
  const [tarifas, setTarifas] = useState([])
  const [carregando, setCarregando] = useState(false)
  const [erro, setErro] = useState('')
  const [sucesso, setSucesso] = useState('')
  const [editando, setEditando] = useState(null)

  const [form, setForm] = useState({
    nome: '',
    data_inicio: '',
    data_fim: '',
    multiplicador: '1.20',
    ativo: true,
  })

  const carregarHoteis = useCallback(async () => {
    try {
      const page = await hotelService.listar(null, { limit: 100 })
      setHoteis(page.items || [])
      if (page.items?.length > 0 && !hotelSelecionado) {
        setHotelSelecionado(page.items[0].id)
      }
    } catch {
      setErro('Erro ao carregar lista de hotéis.')
    }
  }, [hotelSelecionado])

  const carregarTarifas = useCallback(async (hid) => {
    if (!hid) return
    try {
      setCarregando(true)
      const data = await tarifaTemporadaService.listarPorHotel(hid)
      setTarifas(data || [])
    } catch {
      setErro('Erro ao carregar tarifas de temporada do hotel.')
    } finally {
      setCarregando(false)
    }
  }, [])

  useEffect(() => {
    carregarHoteis()
  }, [carregarHoteis])

  useEffect(() => {
    if (hotelSelecionado) {
      carregarTarifas(hotelSelecionado)
    }
  }, [hotelSelecionado, carregarTarifas])

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target
    setForm((prev) => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value,
    }))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setErro('')
    setSucesso('')
    setCarregando(true)

    const payload = {
      hotel_id: hotelSelecionado,
      nome: form.nome.trim(),
      data_inicio: form.data_inicio,
      data_fim: form.data_fim,
      multiplicador: Number.parseFloat(form.multiplicador),
      ativo: form.ativo,
    }

    try {
      if (editando) {
        await tarifaTemporadaService.atualizar(editando.id, payload)
        setSucesso('Tarifa de temporada atualizada com sucesso!')
        setEditando(null)
      } else {
        await tarifaTemporadaService.criar(payload)
        setSucesso('Tarifa de temporada criada com sucesso!')
      }
      setForm({
        nome: '',
        data_inicio: '',
        data_fim: '',
        multiplicador: '1.20',
        ativo: true,
      })
      await carregarTarifas(hotelSelecionado)
    } catch (err) {
      setErro(err.response?.data?.detail || 'Erro ao salvar tarifa de temporada.')
    } finally {
      setCarregando(false)
    }
  }

  const handleEditar = (tarifa) => {
    setEditando(tarifa)
    setForm({
      nome: tarifa.nome,
      data_inicio: tarifa.data_inicio,
      data_fim: tarifa.data_fim,
      multiplicador: String(tarifa.multiplicador),
      ativo: tarifa.ativo,
    })
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const handleRemover = async (id) => {
    if (!window.confirm('Tem certeza que deseja excluir esta tarifa de temporada?')) return
    setErro('')
    setSucesso('')
    try {
      await tarifaTemporadaService.remover(id)
      setSucesso('Tarifa removida com sucesso.')
      await carregarTarifas(hotelSelecionado)
    } catch (err) {
      setErro(err.response?.data?.detail || 'Erro ao remover tarifa.')
    }
  }

  return (
    <div className="container py-4">
      <div className="d-flex justify-content-between align-items-center mb-4">
        <div>
          <h2 className="fw-bold mb-1">📅 Tarifas de Temporada</h2>
          <p className="text-muted mb-0">Gerencie multiplicadores de alta e baixa estação por hotel</p>
        </div>
        <div className="d-flex align-items-center gap-2">
          <label className="fw-semibold text-secondary small">Hotel:</label>
          <select
            className="form-select"
            value={hotelSelecionado}
            onChange={(e) => {
              setHotelSelecionado(e.target.value)
              setEditando(null)
            }}
            style={{ minWidth: '220px' }}
          >
            {hoteis.map((h) => (
              <option key={h.id} value={h.id}>{h.nome}</option>
            ))}
          </select>
        </div>
      </div>

      {erro && <div className="alert alert-danger shadow-sm">{erro}</div>}
      {sucesso && <div className="alert alert-success shadow-sm">{sucesso}</div>}

      {/* formulário */}
      <div className="card shadow-sm border-0 mb-4 p-4">
        <h5 className="fw-bold mb-3">{editando ? '✏️ Editar Tarifa' : '➕ Nova Tarifa de Temporada'}</h5>
        <form onSubmit={handleSubmit}>
          <div className="row g-3">
            <div className="col-md-4">
              <label className="form-label small fw-bold">Nome da Temporada</label>
              <input
                className="form-control"
                name="nome"
                placeholder="Ex: Verão Alta Estação, Carnaval..."
                value={form.nome}
                onChange={handleChange}
                required
              />
            </div>
            <div className="col-md-2">
              <label className="form-label small fw-bold">Data Início</label>
              <input
                type="date"
                className="form-control"
                name="data_inicio"
                value={form.data_inicio}
                onChange={handleChange}
                required
              />
            </div>
            <div className="col-md-2">
              <label className="form-label small fw-bold">Data Fim</label>
              <input
                type="date"
                className="form-control"
                name="data_fim"
                value={form.data_fim}
                onChange={handleChange}
                required
              />
            </div>
            <div className="col-md-2">
              <label className="form-label small fw-bold">Multiplicador</label>
              <input
                type="number"
                step="0.05"
                min="0.1"
                className="form-control"
                name="multiplicador"
                value={form.multiplicador}
                onChange={handleChange}
                required
              />
              <span className="form-text small">Ex: 1.25 (+25%) ou 0.85 (-15%)</span>
            </div>
            <div className="col-md-2 d-flex align-items-center mt-4">
              <div className="form-check">
                <input
                  type="checkbox"
                  className="form-check-input"
                  id="ativoCheck"
                  name="ativo"
                  checked={form.ativo}
                  onChange={handleChange}
                />
                <label className="form-check-label fw-semibold" htmlFor="ativoCheck">Ativa</label>
              </div>
            </div>
          </div>
          <div className="d-flex gap-2 mt-3">
            <button className="btn btn-primary" type="submit" disabled={carregando}>
              {editando ? 'Salvar Alterações' : 'Cadastrar Tarifa'}
            </button>
            {editando && (
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => {
                  setEditando(null)
                  setForm({
                    nome: '',
                    data_inicio: '',
                    data_fim: '',
                    multiplicador: '1.20',
                    ativo: true,
                  })
                }}
              >
                Cancelar
              </button>
            )}
          </div>
        </form>
      </div>

      {/* tabela de tarifas */}
      <div className="card shadow-sm border-0 p-3">
        <h5 className="fw-bold mb-3">Tarifas Cadastradas</h5>
        <table className="table table-striped table-hover align-middle mb-0">
          <thead className="table-dark">
            <tr>
              <th>Nome</th>
              <th>Período</th>
              <th>Multiplicador</th>
              <th>Impacto Estimado</th>
              <th>Status</th>
              <th>Ações</th>
            </tr>
          </thead>
          <tbody>
            {tarifas.length === 0 ? (
              <tr>
                <td colSpan={6} className="text-center py-4 text-muted">
                  Nenhuma tarifa de temporada cadastrada para este hotel.
                </td>
              </tr>
            ) : (
              tarifas.map((t) => (
                <tr key={t.id}>
                  <td className="fw-bold">{t.nome}</td>
                  <td>
                    {new Date(t.data_inicio + 'T00:00:00').toLocaleDateString('pt-BR')} até{' '}
                    {new Date(t.data_fim + 'T00:00:00').toLocaleDateString('pt-BR')}
                  </td>
                  <td><span className="badge bg-info text-dark fs-6">{t.multiplicador}x</span></td>
                  <td>
                    {t.multiplicador > 1 ? (
                      <span className="text-danger fw-semibold">+{Math.round((t.multiplicador - 1) * 100)}%</span>
                    ) : t.multiplicador < 1 ? (
                      <span className="text-success fw-semibold">-{Math.round((1 - t.multiplicador) * 100)}%</span>
                    ) : (
                      <span className="text-muted">Tarifa Base (0%)</span>
                    )}
                  </td>
                  <td>
                    {t.ativo ? (
                      <span className="badge bg-success">Ativa</span>
                    ) : (
                      <span className="badge bg-secondary">Inativa</span>
                    )}
                  </td>
                  <td>
                    <button type="button" className="btn btn-sm btn-warning me-2" onClick={() => handleEditar(t)}>
                      Editar
                    </button>
                    <button type="button" className="btn btn-sm btn-danger" onClick={() => handleRemover(t.id)}>
                      Excluir
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}