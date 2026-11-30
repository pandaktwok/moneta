/**
 * A Moneta pode aparecer dentro do Janus (menus WhatsApp, Instagram e E-mail de lá). Nesse caso
 * ela mostra só o conteúdo, sem o próprio menu.
 */
export const naJanela = () => window.self !== window.top

/**
 * Leva para a página de autorização de um serviço externo (Google, Meta). Essas páginas se recusam
 * a abrir dentro de outra; então, dentro do Janus, elas vão para uma aba nova.
 *
 * `buscar` devolve o endereço. A aba é aberta antes da espera, senão o navegador a bloqueia.
 * Devolve false quando `buscar` não trouxe endereço.
 */
export async function irParaFora(buscar) {
  const aba = naJanela() ? window.open('', '_blank') : null
  let url
  try {
    url = await buscar()
  } catch (e) {
    aba?.close()
    throw e
  }
  if (!url) {
    aba?.close()
    return false
  }
  if (aba) {
    aba.opener = null
    aba.location.href = url
  } else if (naJanela()) {
    // aba bloqueada: sai da janela e abre na página inteira
    window.top.location.href = url
  } else {
    window.location.href = url
  }
  return true
}
