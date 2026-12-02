import { render } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import HotelSkeleton from '../HotelSkeleton'
import ReservaSkeleton from '../ReservaSkeleton'

describe('Skeletons de carregamento', () => {
  it('renderiza a quantidade solicitada de HotelSkeleton', () => {
    const { container } = render(<HotelSkeleton count={4} />)
    expect(container.querySelectorAll('.card')).toHaveLength(4)
  })

  it('renderiza a quantidade solicitada de ReservaSkeleton', () => {
    const { container } = render(<ReservaSkeleton count={3} />)
    expect(container.querySelectorAll('.card')).toHaveLength(3)
  })
})