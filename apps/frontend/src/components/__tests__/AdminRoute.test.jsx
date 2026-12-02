import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it } from 'vitest'
import AdminRoute from '../AdminRoute'

describe('AdminRoute', () => {
  beforeEach(() => {
    localStorage.clear()
  })

  it('redireciona usuário não-admin para a home', () => {
    localStorage.setItem('user_profile', JSON.stringify({ nome: 'Cliente', is_admin: false }))

    render(
      <MemoryRouter initialEntries={['/admin/auditoria']}>
        <Routes>
          <Route path="/" element={<div>Página Pública</div>} />
          <Route
            path="/admin/auditoria"
            element={<AdminRoute><div>Painel Admin</div></AdminRoute>}
          />
        </Routes>
      </MemoryRouter>
    )

    expect(screen.getByText('Página Pública')).toBeInTheDocument()
    expect(screen.queryByText('Painel Admin')).not.toBeInTheDocument()
  })

  it('renderiza o conteúdo protegido para usuário admin', () => {
    localStorage.setItem('user_profile', JSON.stringify({ nome: 'Gestor', is_admin: true }))

    render(
      <MemoryRouter initialEntries={['/admin/auditoria']}>
        <Routes>
          <Route
            path="/admin/auditoria"
            element={<AdminRoute><div>Painel Admin</div></AdminRoute>}
          />
        </Routes>
      </MemoryRouter>
    )

    expect(screen.getByText('Painel Admin')).toBeInTheDocument()
  })
})