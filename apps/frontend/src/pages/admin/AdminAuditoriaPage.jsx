import { useCallback, useEffect, useState } from 'react'
import PaginationControls from '../../components/PaginationControls'
import { auditoriaService } from '../../services/catalogo'

const PAGE_SIZE = 15

export default function AdminAuditoriaPage() {
  const [logs, setLogs] = useState([])
  const [total, setTotal] = useState(0)
  const [offset, setOffset] = useState(0)
  const [tiposEventos, setTiposEventos] = useState([])
  const [filtroTipo, setFiltroTipo] = useState('')
  const [filtroReserva, setFiltroReserva] = useState('')
  const [carregando, setCarregando] = useState(false)
  const [erro, setErro] = useState('')
  const [logSelecionado, setLogSelecionado] = useState(null)

  const carregarTipos = async () => {
    try {
      const data = await auditoriaService.listarTiposEventos()
      setTiposEventos(data || [])
    } catch {
      // Tipos opcionais para filtro
    }
  }

  const carregarLogs = useCallback(async (off = offset) => {
    try {
      setCarregando(true)
      setErro('')
      const filtros = {}
      if (filtroTipo) filtros.tipo_evento = filtroTipo
      if (filtroReserva.trim()) filtros.reserva_id = filtroReserva.trim()

      const res = await auditoriaService.listar(filtros, { limit: PAGE_SIZE, offset: off })
      setLogs(res.items || [])
      setTotal(res.total || 0)
      setOffset(res.offset || 0)
    } catch (err) {
      setErro(err.response?.data?.detail || 'Erro ao carregar logs de auditoria do MongoDB.')
    } finally {
      setCarregando(false)
    }
  }, [filtroTipo, filtroReserva, offset])

  useEffect(() => {
    carregarTipos()
  }, [])

  useEffect(() => {
    carregarLogs(offset)
  }, [carregarLogs, offset])

  const aplicarFiltros = (e) => {
    e.preventDefault()
    setOffset(0)
    carregarLogs(0)
  }

  const limparFiltros = () => {
    setFiltroTipo('')
    setFiltroReserva('')
    setOffset(0)
  }

  return (
    <div className="container py-4">
      <div className="d-flex justify-content-between align-items-center mb-4">
        <div>
          <h2 className="fw-bold mb-1">📜 Trilha de Auditoria (MongoDB)</h2>
          <p className="text-muted mb-0">Rastreamento de eventos operacionais, cancelamentos e transações críticas (UC11)</p>
        </div>
        <button
          type="button"
          className="btn btn-outline-primary btn-sm"
          onClick={() => carregarLogs(offset)}
          disabled={carregando}
        >
          🔄 Atualizar
        </button>
      </div>

      {erro && <div className="alert alert-danger shadow-sm">{erro}</div>}

      {/* Barra de Filtros */}
      <div className="card shadow-sm border-0 mb-4 p-3 bg-light">
        <form onSubmit={aplicarFiltros} className="row g-2 align-items-center">
          <div className="col-md-4">
            <select
              className="form-select form-select-sm"
              value={filtroTipo}
              onChange={(e) => setFiltroTipo(e.target.value)}
            >
              <option value="">Todos os Tipos de Eventos</option>
              {tiposEventos.map((tipo) => (
                <option key={tipo} value={tipo}>{tipo}</option>
              ))}
              <option value="CANCELAMENTO_RESERVA">CANCELAMENTO_RESERVA</option>
            </select>
          </div>
          <div className="col-md-5">
            <input
              type="text"
              className="form-control form-control-sm"
              placeholder="Buscar por ID da Reserva..."
              value={filtroReserva}
              onChange={(e) => setFiltroReserva(e.target.value)}
            />
          </div>
          <div className="col-md-3 d-flex gap-2">
            <button type="submit" className="btn btn-primary btn-sm px-3" disabled={carregando}>
              Filtrar
            </button>
            <button
              type="button"
              className="btn btn-outline-secondary btn-sm"
              onClick={limparFiltros}
              disabled={carregando}
            >
              Limpar
            </button>
          </div>
        </form>
      </div>

      {/* Tabela de Logs */}
      <div className="card shadow-sm border-0 p-3 mb-4">
        <div className="d-flex justify-content-between align-items-center mb-3">
          <h5 className="fw-bold mb-0">Eventos Registrados ({total})</h5>
          {carregando && <span className="spinner-border spinner-border-sm text-primary"></span>}
        </div>

        <div className="table-responsive">
          <table className="table table-hover align-middle mb-0">
            <thead className="table-dark">
              <tr>
                <th>Data / Hora</th>
                <th>Evento</th>
                <th>Reserva ID</th>
                <th>Cenário / Detalhes</th>
                <th>Multa</th>
                <th>Reembolso</th>
                <th>Ação</th>
              </tr>
            </thead>
            <tbody>
              {logs.length === 0 ? (
                <tr>
                  <td colSpan={7} className="text-center py-4 text-muted">
                    Nenhum registro de auditoria encontrado para os filtros selecionados.
                  </td>
                </tr>
              ) : (
                logs.map((log) => (
                  <tr key={log.id}>
                    <td className="small text-nowrap">
                      {log.data_cancelamento || log.timestamp
                        ? new Date(log.data_cancelamento || log.timestamp).toLocaleString('pt-BR')
                        : '—'}
                    </td>
                    <td>
                      <span className="badge bg-secondary">{log.tipo_evento || 'AUDIT_LOG'}</span>
                    </td>
                    <td className="small font-monospace text-truncate" style={{ maxWidth: '140px' }}>
                      {log.reserva_id || '—'}
                    </td>
                    <td className="small">
                      <span className="fw-semibold text-dark">{log.cenario || log.mensagem || '—'}</span>
                      {log.motivo_usuario && (
                        <div className="text-muted fst-italic">&ldquo;Motivo: {log.motivo_usuario}&rdquo;</div>
                      )}
                    </td>
                    <td>
                      {log.valor_multa !== undefined ? (
                        <span className="fw-bold text-danger">R$ {Number(log.valor_multa).toFixed(2)}</span>
                      ) : (
                        '—'
                      )}
                    </td>
                    <td>
                      {log.valor_reembolso !== undefined ? (
                        <span className="fw-bold text-success">R$ {Number(log.valor_reembolso).toFixed(2)}</span>
                      ) : (
                        '—'
                      )}
                    </td>
                    <td>
                      <button
                        type="button"
                        className="btn btn-sm btn-outline-info"
                        onClick={() => setLogSelecionado(log)}
                      >
                        Ver JSON
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        <div className="mt-3">
          <PaginationControls
            offset={offset}
            limit={PAGE_SIZE}
            total={total}
            disabled={carregando}
            onPageChange={setOffset}
          />
        </div>
      </div>

      {/* Modal de Detalhes em JSON do Log */}
      {logSelecionado && (
        <div className="modal fade show d-block" tabIndex="-1" style={{ backgroundColor: 'rgba(0,0,0,0.5)' }}>
          <div className="modal-dialog modal-lg modal-dialog-centered">
            <div className="modal-content shadow border-0">
              <div className="modal-header bg-dark text-white">
                <h5 className="modal-title">Detalhes do Evento de Auditoria</h5>
                <button
                  type="button"
                  className="btn-close btn-close-white"
                  onClick={() => setLogSelecionado(null)}
                ></button>
              </div>
              <div className="modal-body">
                <pre className="bg-light p-3 rounded border small text-dark" style={{ maxHeight: '400px', overflowY: 'auto' }}>
                  {JSON.stringify(logSelecionado, null, 2)}
                </pre>
              </div>
              <div className="modal-footer">
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => setLogSelecionado(null)}
                >
                  Fechar
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}