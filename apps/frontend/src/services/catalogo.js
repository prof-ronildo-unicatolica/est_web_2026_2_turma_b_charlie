import api from './api'

export const cidadeService = {
  listar:    ()            => api.get('/cidades').then(r => r.data),
  criar:     (payload)     => api.post('/admin/cidades', payload).then(r => r.data),
  atualizar: (id, payload) => api.put(`/admin/cidades/${id}`, payload).then(r => r.data),
  remover:   (id)          => api.delete(`/admin/cidades/${id}`),
}


export const hotelService = {
  listar: (cidadeId = null, pagination = {}) => {
    const params = { ...pagination }
    if (cidadeId) params.cidade_id = cidadeId
    return api.get('/hoteis', { params }).then(r => r.data)
  },
  obterPorId: (id)          => api.get(`/hoteis/${id}`).then(r => r.data),
  criar:      (payload)     => api.post('/admin/hoteis', payload).then(r => r.data),
  atualizar:  (id, payload) => api.put(`/admin/hoteis/${id}`, payload).then(r => r.data),
  remover:    (id)          => api.delete(`/admin/hoteis/${id}`),
  adicionarComodidade: (hotelId, comodidadeId) =>
    api.post(`/admin/hoteis/${hotelId}/comodidades/${comodidadeId}`).then(r => r.data),
  removerComodidade: (hotelId, comodidadeId) =>
    api.delete(`/admin/hoteis/${hotelId}/comodidades/${comodidadeId}`),
}


export const comodidadeService = {
  listar:    ()            => api.get('/admin/comodidades').then(r => r.data),
  criar:     (payload)     => api.post('/admin/comodidades', payload).then(r => r.data),
  atualizar: (id, payload) => api.put(`/admin/comodidades/${id}`, payload).then(r => r.data),
  remover:   (id)          => api.delete(`/admin/comodidades/${id}`),
}


export const quartoService = {
  listar: (hotelId = null, pagination = {}) => {
    const params = { ...pagination }
    if (hotelId) params.hotel_id = hotelId
    return api.get('/admin/quartos', { params }).then(r => r.data)
  },
  obterPorId: (id)          => api.get(`/admin/quartos/${id}`).then(r => r.data),
  criar:      (payload)     => api.post('/admin/quartos', payload).then(r => r.data),
  atualizar:  (id, payload) => api.put(`/admin/quartos/${id}`, payload).then(r => r.data),
  remover:    (id)          => api.delete(`/admin/quartos/${id}`),
}


export const buscaService = {
  buscarHoteis: (filtros = {}) => {
    const cleanParams = {}
    Object.keys(filtros).forEach((key) => {
      if (filtros[key] !== '' && filtros[key] !== null && filtros[key] !== undefined) {
        cleanParams[key] = filtros[key]
      }
    })
    return api.get('/busca', { params: cleanParams }).then(r => r.data)
  },
  reconstruirCatalogoMongo: () => api.post('/admin/catalogo/rebuild').then(r => r.data),
}


export const cotacaoService = {
  calcular: (payload) => api.post('/cotacao', payload).then(r => r.data),
}

export const servicoAdicionalService = {
  listarPorHotel: (hotelId) =>
    api.get('/servicos-adicionais', { params: { hotel_id: hotelId } }).then(r => r.data),
  criar: (payload) => api.post('/admin/servicos-adicionais', payload).then(r => r.data),
  atualizar: (id, payload) => api.put(`/admin/servicos-adicionais/${id}`, payload).then(r => r.data),
  remover: (id) => api.delete(`/admin/servicos-adicionais/${id}`),
}

export const tarifaTemporadaService = {
  listarPorHotel: (hotelId) =>
    api.get('/admin/tarifas-temporada', { params: { hotel_id: hotelId } }).then(r => r.data),
  criar: (payload) => api.post('/admin/tarifas-temporada', payload).then(r => r.data),
  atualizar: (id, payload) => api.put(`/admin/tarifas-temporada/${id}`, payload).then(r => r.data),
  remover: (id) => api.delete(`/admin/tarifas-temporada/${id}`),
}

export const reservaService = {
  criar: (payload) => api.post('/reservas', payload).then(r => r.data),
  listarMinhasReservas: (pagination = {}) => api.get('/reservas', { params: pagination }).then((r) => r.data),
  consultarStatus: (id) => api.get(`/reservas/${id}`).then(r => r.data),
  obterPorId: (id) => api.get(`/reservas/${id}`).then((r) => r.data),
  obterPreviewCancelamento: (id) => api.get(`/reservas/${id}/cancelamento-preview`).then((r) => r.data),
  cancelar: (id, payload = {}) => api.post(`/reservas/${id}/cancelar`, payload).then((r) => r.data),
}

export const avaliacaoService = {
  criar: (payload) => api.post('/avaliacoes', payload).then((r) => r.data),
  listarPorHotel: (hotelId) => api.get(`/avaliacoes/hotel/${hotelId}`).then((r) => r.data),
  obterResumoHotel: (hotelId) => api.get(`/avaliacoes/hotel/${hotelId}/resumo`).then((r) => r.data),
  obterPorReserva: (reservaId) => api.get(`/avaliacoes/reserva/${reservaId}`).then((r) => r.data),
}

export const auditoriaService = {
  listar: (filtros = {}, pagination = {}) => {
    const params = { ...pagination, ...filtros }
    return api.get('/admin/auditoria', { params }).then((r) => r.data)
  },
  listarTiposEventos: () => api.get('/admin/auditoria/tipos-eventos').then((r) => r.data),
}