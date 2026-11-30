/**
 * Endereço do Janus, o hub de acesso único: o de onde a pessoa veio (cookie gravado na entrada)
 * ou o configurado no site (janus_url). Vazio quando o programa é usado sem o Janus.
 */
export function janusUrl() {
  const cookie = document.cookie.match(/(?:^|;\s*)janus_url=([^;]*)/)
  const url = cookie
    ? decodeURIComponent(cookie[1].replace(/^"|"$/g, ''))
    : window.janus_url || ''
  return /^https?:\/\//.test(url) ? url : ''
}

/** Nome com que o hub se apresenta: o da instituição, quando preenchido lá. */
export function janusNome() {
  const cookie = document.cookie.match(/(?:^|;\s*)janus_nome=([^;]*)/)
  try {
    return (cookie && decodeURIComponent(cookie[1])) || 'Janus'
  } catch {
    return 'Janus'
  }
}

export function rotuloVoltar() {
  const nome = janusNome()
  return nome === 'Janus' ? __('Back to Janus') : __('Back to {0}', [nome])
}

export function backToJanus() {
  window.location.href = janusUrl()
}
