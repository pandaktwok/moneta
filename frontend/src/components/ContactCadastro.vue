<template>
  <!-- Ficha do contato em Contatos: redes sociais cadastradas e o cadastro do fornecedor. -->
  <div v-if="ficha" class="border-b border-outline-gray-1">
    <div v-if="links.length" class="flex flex-wrap gap-2 px-5 pt-4">
      <a v-for="n in links" :key="n.key" :href="n.url || undefined" target="_blank" rel="noopener noreferrer" class="panda-chip" :class="n.url && 'hover:bg-surface-gray-3'" :title="n.value">
        <component :is="icons[n.key]" class="h-4 w-4" />
        <span class="max-w-40 truncate">{{ n.key === 'outra' ? n.value : n.label }}</span>
      </a>
    </div>

    <button class="panda-acc-head !px-5" @click="open = !open">
      <LucideIdCard class="h-5 w-5 text-[var(--panda-primary)]" />
      <span class="flex-1 text-left">{{ ficha.is_supplier ? __('Supplier registration') : __('Registration') }}</span>
      <span v-if="ficha.missing_required" class="panda-missing">{{ ficha.missing_required }} {{ ficha.missing_required === 1 ? __('item missing') : __('items missing') }}</span>
      <span v-else class="flex items-center gap-1 text-sm text-ink-green-9"><LucideCircleCheck class="h-4 w-4" />{{ __('Complete') }}</span>
      <LucideChevronDown class="h-5 w-5 transition-transform" :class="open && 'rotate-180'" />
    </button>
    <div v-if="open" class="px-5 pb-5">
      <CadastroForm :ficha="ficha" :busy="busy" @save="save" />
    </div>
  </div>
</template>

<script setup>
import CadastroForm from '@/components/CadastroForm.vue'
import LucideInstagram from '~icons/lucide/camera'
import LucideFacebook from '~icons/lucide/thumbs-up'
import LucideTwitter from '~icons/lucide/at-sign'
import LucideYoutube from '~icons/lucide/circle-play'
import LucideMusic from '~icons/lucide/music'
import LucideLink from '~icons/lucide/link'
import { useStorage } from '@vueuse/core'
import { call, toast } from 'frappe-ui'
import { computed, ref, watch } from 'vue'

const props = defineProps({ contact: { type: String, required: true } })
const emit = defineEmits(['saved'])

const ficha = ref(null)
const busy = ref(false)
const open = useStorage('pandaContactCadastro', true)
const icons = { instagram: LucideInstagram, facebook: LucideFacebook, x: LucideTwitter, youtube: LucideYoutube, spotify: LucideMusic, outra: LucideLink }
const base = { instagram: 'https://instagram.com/', facebook: 'https://facebook.com/', x: 'https://x.com/', youtube: 'https://youtube.com/@' }

// "@usuario" vira link do perfil; o que já é link fica como está; texto solto (ex.: "Outra") não vira link.
function url(key, value) {
  const t = value.trim()
  if (/^https?:\/\//i.test(t)) return t
  if (/^[\w-]+(\.[\w-]+)+(\/\S*)?$/.test(t)) return 'https://' + t
  const user = t.replace(/^@/, '')
  return base[key] && /^[\w.\-]+$/.test(user) ? base[key] + user : ''
}
const links = computed(() => (ficha.value?.networks || []).filter((n) => n.value).map((n) => ({ ...n, url: url(n.key, n.value) })))

const msg = (e) => e?.messages?.[0] || e?.message || String(e)
async function load() {
  try {
    ficha.value = await call('crm.panda.cadastro.get_cadastro', { contact: props.contact })
  } catch (e) {
    ficha.value = null
  }
}
async function save(data) {
  busy.value = true
  try {
    ficha.value = await call('crm.panda.cadastro.save_cadastro', { contact: props.contact, data })
    toast.success(__('Saved'))
    emit('saved')
  } catch (e) {
    toast.error(msg(e))
  } finally {
    busy.value = false
  }
}
watch(() => props.contact, load, { immediate: true })
</script>
