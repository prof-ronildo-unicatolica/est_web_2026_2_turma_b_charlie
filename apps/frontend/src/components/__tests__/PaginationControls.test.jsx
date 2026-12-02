import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import PaginationControls from '../PaginationControls'

describe('PaginationControls', () => {
  it('exibe faixa de itens e navega corretamente', () => {
    const onPageChange = vi.fn()
    render(<PaginationControls offset={20} limit={20} total={55} onPageChange={onPageChange} />)

    expect(screen.getByText('Exibindo 21-40 de 55')).toBeInTheDocument()

    const btnAnterior = screen.getByRole('button', { name: 'Anterior' })
    const btnProxima = screen.getByRole('button', { name: 'Próxima' })

    expect(btnAnterior).toBeEnabled()
    expect(btnProxima).toBeEnabled()

    fireEvent.click(btnAnterior)
    expect(onPageChange).toHaveBeenCalledWith(0)

    fireEvent.click(btnProxima)
    expect(onPageChange).toHaveBeenCalledWith(40)
  })

  it('desabilita botões nos limites da paginação', () => {
    render(<PaginationControls offset={0} limit={20} total={10} onPageChange={vi.fn()} />)
    expect(screen.getByRole('button', { name: 'Anterior' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Próxima' })).toBeDisabled()
  })
})