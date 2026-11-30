import { useCallback, useEffect, useState } from 'react'
import { hotelService, servicoAdicionalService } from '../../services/catalogo'

export default function AdminServicosPage() {
  const [hoteis, setHoteis] = useState([])
  const [hotelSelecionado, setHotelSelecionado] = useState('')
  const [servicos, setServicos] = useState([])
  const [carregando, setCarregando] = useState(false)
  const [erro, setErro] = useState('')
  const [sucesso, setSucesso] = useState('')
  const [editando, setEditando] = useState(null)

  const [form, setForm] = useState({
    nome: '',
    descricao: '',
    preco: '',
    por_diaria: true,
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
      setErro('Erro ao carregar hotéis.')
    }
  }, [hotelSelecionado])

  const carregarServicos = useCallback(async (hid) => {
    if (!hid) return
    try {
      setCarregando(true)
      const data = await servicoAdicionalService.listarPorHotel(hid)
      setServicos(data || [])
    } catch {
      setErro('Erro ao carregar serviços adicionais.')
    } finally {
      setCarregando(false)
    }
  }, [])

  useEffect(() => {
    carregarHoteis()
  }, [carregarHoteis])

  useEffect(() => {
    if (hotelSelecionado) {
      carregarServicos(hotelSelecionado)
    }
  }, [hotelSelecionado, carregarServicos])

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
      descricao: form.descricao.trim() || null,
      preco: Number.parseFloat(form.preco),
      por_diaria: form.por_diaria,
      ativo: form.ativo,
    }

    try {
      if (editando) {
        await servicoAdicionalService.atualizar(editando.id, payload)
        setSucesso('Serviço adicional atualizado com sucesso!')
        setEditando(null)
      } else {
        await servicoAdicionalService.criar(payload)
        setSucesso('Serviço adicional cadastrado com sucesso!')
      }
      setForm({
        nome: '',
        descricao: '',
        preco: '',
        por_diaria: true,
        ativo: true,
      })
      await carregarServicos(hotelSelecionado)
    } catch (err) {
      setErro(err.response?.data?.detail || 'Erro ao salvar serviço adicional.')
    } finally {
      setCarregando(false)
    }
  }

  const handleEditar = (serv) => {
    setEditando(serv)
    setForm({
      nome: serv.nome,
      descricao: serv.descricao || '',
      preco: String(serv.preco),
      por_diaria: serv.por_diaria,
      ativo: serv.ativo,
    })
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const handleRemover = async (id) => {
    if (!window.confirm('Tem certeza que deseja excluir este serviço adicional?')) return
    setErro('')
    setSucesso('')
    try {
      await servicoAdicionalService.remover(id)
      setSucesso('Serviço removido com sucesso.')
      await carregarServicos(hotelSelecionado)
    } catch (err) {
      setErro(err.response?.data?.detail || 'Erro ao remover serviço.')
    }
  }

  return (
    <div className="container py-4">
      <div className="d-flex justify-content-between align-items-center mb-4">
        <div>
          <h2 className="fw-bold mb-1">🛎️ Serviços Adicionais</h2>
          <p className="text-muted mb-0">Cadastre e configure extras para os hóspedes adicionarem à cotação</p>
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

      {/* Formulário */}
      <div className="card shadow-sm border-0 mb-4 p-4">
        <h5 className="fw-bold mb-3">{editando ? '✏️ Editar Serviço' : '➕ Novo Serviço Adicional'}</h5>
        <form onSubmit={handleSubmit}>
          <div className="row g-3">
            <div className="col-md-4">
              <label className="form-label small fw-bold">Nome do Serviço</label>
              <input
                className="form-control"
                name="nome"
                placeholder="Ex: Café da Manhã Buffet, Transfer Aeroporto..."
                value={form.nome}
                onChange={handleChange}
                required
              />
            </div>
            <div className="col-md-4">
              <label className="form-label small fw-bold">Descrição</label>
              <input
                className="form-control"
                name="descricao"
                placeholder="Detalhes opcionais do serviço..."
                value={form.descricao}
                onChange={handleChange}
              />
            </div>
            <div className="col-md-2">
              <label className="form-label small fw-bold">Preço (R$)</label>
              <input
                type="number"
                step="0.50"
                min="0"
                className="form-control"
                name="preco"
                placeholder="0.00"
                value={form.preco}
                onChange={handleChange}
                required
              />
            </div>
            <div className="col-md-2 d-flex flex-column justify-content-center">
              <div className="form-check mb-1">
                <input
                  type="checkbox"
                  className="form-check-input"
                  id="porDiariaCheck"
                  name="por_diaria"
                  checked={form.por_diaria}
                  onChange={handleChange}
                />
                <label className="form-check-label small fw-semibold" htmlFor="porDiariaCheck">
                  Cobrar por Diária
                </label>
              </div>
              <div className="form-check">
                <input
                  type="checkbox"
                  className="form-check-input"
                  id="ativoCheckServ"
                  name="ativo"
                  checked={form.ativo}
                  onChange={handleChange}
                />
                <label className="form-check-label small fw-semibold" htmlFor="ativoCheckServ">
                  Ativo
                </label>
              </div>
            </div>
          </div>
          <div className="d-flex gap-2 mt-3">
            <button className="btn btn-primary" type="submit" disabled={carregando}>
              {editando ? 'Salvar Alterações' : 'Cadastrar Serviço'}
            </button>
            {editando && (
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => {
                  setEditando(null)
                  setForm({
                    nome: '',
                    descricao: '',
                    preco: '',
                    por_diaria: true,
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

      {/* Tabela de Serviços */}
      <div className="card shadow-sm border-0 p-3">
        <h5 className="fw-bold mb-3">Serviços Disponíveis</h5>
        <table className="table table-striped table-hover align-middle mb-0">
          <thead className="table-dark">
            <tr>
              <th>Nome</th>
              <th>Descrição</th>
              <th>Preço</th>
              <th>Modelo de Cobrança</th>
              <th>Status</th>
              <th>Ações</th>
            </tr>
          </thead>
          <tbody>
            {servicos.length === 0 ? (
              <tr>
                <td colSpan={6} className="text-center py-4 text-muted">
                  Nenhum serviço adicional cadastrado para este hotel.
                </td>
              </tr>
            ) : (
              servicos.map((s) => (
                <tr key={s.id}>
                  <td className="fw-bold">{s.nome}</td>
                  <td className="text-muted small">{s.descricao || '—'}</td>
                  <td className="fw-bold text-primary">R$ {Number(s.preco).toFixed(2)}</td>
                  <td>
                    {s.por_diaria ? (
                      <span className="badge bg-primary-subtle text-primary border border-primary-subtle">
                        Por Diária
                      </span>
                    ) : (
                      <span className="badge bg-secondary-subtle text-secondary border border-secondary-subtle">
                        Taxa Única por Estadia
                      </span>
                    )}
                  </td>
                  <td>
                    {s.ativo ? (
                      <span className="badge bg-success">Ativo</span>
                    ) : (
                      <span className="badge bg-secondary">Inativo</span>
                    )}
                  </td>
                  <td>
                    <button type="button" className="btn btn-sm btn-warning me-2" onClick={() => handleEditar(s)}>
                      Editar
                    </button>
                    <button type="button" className="btn btn-sm btn-danger" onClick={() => handleRemover(s.id)}>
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