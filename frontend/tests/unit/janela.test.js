// Autorizações externas (Google, Meta) quando a Moneta está dentro do Janus.
import { afterEach, describe, expect, it, vi } from 'vitest'
import { irParaFora, naJanela } from '@/composables/janela'

function janela({ dentro, bloqueia = false }) {
  const aba = { opener: {}, location: { href: '' }, close: vi.fn() }
  const w = { location: { href: 'moneta' }, open: vi.fn(() => (bloqueia ? null : aba)) }
  w.self = w
  w.top = dentro ? { location: { href: 'janus' } } : w
  vi.stubGlobal('window', w)
  return { w, aba }
}

describe('Moneta dentro do Janus', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('sabe se está em uma janela', () => {
    janela({ dentro: false })
    expect(naJanela()).toBe(false)
    janela({ dentro: true })
    expect(naJanela()).toBe(true)
  })

  it('fora da janela, a autorização abre na própria página', async () => {
    const { w } = janela({ dentro: false })
    expect(await irParaFora(async () => 'https://exemplo.org/ok')).toBe(true)
    expect(w.location.href).toBe('https://exemplo.org/ok')
    expect(w.open).not.toHaveBeenCalled()
  })

  it('dentro da janela, abre em aba nova, sem acesso de volta', async () => {
    const { w, aba } = janela({ dentro: true })
    await irParaFora(async () => 'https://exemplo.org/ok')
    expect(aba.location.href).toBe('https://exemplo.org/ok')
    expect(aba.opener).toBeNull()
    expect(w.location.href).toBe('moneta')
  })

  it('com a aba bloqueada, usa a página inteira', async () => {
    const { w } = janela({ dentro: true, bloqueia: true })
    await irParaFora(async () => 'https://exemplo.org/ok')
    expect(w.top.location.href).toBe('https://exemplo.org/ok')
  })

  it('sem endereço ou com erro, fecha a aba aberta', async () => {
    const { aba } = janela({ dentro: true })
    expect(await irParaFora(async () => undefined)).toBe(false)
    await expect(
      irParaFora(async () => {
        throw new Error('recusado')
      }),
    ).rejects.toThrow('recusado')
    expect(aba.close).toHaveBeenCalledTimes(2)
  })
})
