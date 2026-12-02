import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import BuscaHoteisPage from '../BuscaHoteisPage'
import { buscaService, cidadeService } from '../../services/catalogo'

vi.mock('../../services/catalogo', () => ({
  cidadeService: { listar: vi.fn() },
  buscaService: { buscarHoteis: vi.fn() },
}))

describe('BuscaHoteisPage', () => {
  it('renderiza hotéis retornados pelo catálogo MongoDB', async () => {
    cidadeService.listar.mockResolvedValue([{ id: '1', nome: 'Fortaleza' }])
    buscaService.buscarHoteis.mockResolvedValue({
      total: 1,
      offset: 0,
      hoteis: [
        {
          hotel_id: 'h1',
          nome: 'Hotel Costa Atlântica',
          cidade_nome: 'Fortaleza',
          categoria_estrelas: 5,
          comodidades: ['Wi-Fi', 'Piscina'],
          preco_minimo: 320,
        },
      ],
    })

    render(
      <MemoryRouter>
        <BuscaHoteisPage />
      </MemoryRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Hotel Costa Atlântica')).toBeInTheDocument()
    })
    expect(screen.getByText('R$ 320.00')).toBeInTheDocument()
  })

  it('exibe mensagem de erro quando a busca falha', async () => {
    cidadeService.listar.mockRejectedValue(new Error('Falha de rede'))
    buscaService.buscarHoteis.mockRejectedValue(new Error('Falha de rede'))

    render(
      <MemoryRouter>
        <BuscaHoteisPage />
      </MemoryRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Erro ao conectar ao catálogo MongoDB.')).toBeInTheDocument()
    })
  })
})