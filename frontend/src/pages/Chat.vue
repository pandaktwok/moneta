<template>
  <LayoutHeader>
    <template #left-header>
      <Breadcrumbs :items="[{ label: channel === 'WhatsApp' ? 'WhatsApp' : 'Instagram' }]" />
    </template>
    <template #right-header>
      <Button v-if="channel === 'WhatsApp'" variant="ghost" :loading="syncing" :label="__('Check for new messages')" @click="syncNow(true)">
        <template #prefix><LucideRefreshCw class="h-4 w-4" /></template>
      </Button>
      <Button variant="ghost" :label="__('Connection settings')" @click="openSettings">
        <template #prefix><LucideSettings class="h-4 w-4" /></template>
      </Button>
    </template>
  </LayoutHeader>

  <!-- canal ainda não conectado -->
  <div v-if="notConnected" class="panda-canvas flex min-h-0 flex-1 flex-col items-center justify-center gap-8 p-6">
    <div class="panda-card max-w-md p-8 text-center">
      <LucideMessagesSquare class="mx-auto h-10 w-10 text-[var(--panda-accent)]" />
      <h2 class="mt-3 text-xl-semibold text-ink-gray-9">
        {{ channel === 'WhatsApp' ? __('No WhatsApp connected') : __('No Instagram account connected') }}
      </h2>
      <p class="mt-2 text-p-base text-ink-gray-7">
        {{
          status.is_admin
            ? channel === 'WhatsApp'
              ? __('Connect a number (QR Code via Evolution API, or the official Meta API) to answer your contacts here.')
              : __('Connect an Instagram Business or Creator account to answer your contacts here.')
            : __('Ask an administrator to connect this channel.')
        }}
      </p>
      <div v-if="status.is_admin" class="mt-4 flex justify-center gap-2">
        <Button
          v-if="channel === 'WhatsApp' && status.configured && status.mode === 'evolution'"
          variant="solid"
          size="md"
          :loading="connecting"
          :label="__('Connect WhatsApp')"
          @click="connectWa"
        />
        <Button
          size="md"
          :variant="channel === 'WhatsApp' && status.configured && status.mode === 'evolution' ? 'outline' : 'solid'"
          :label="channel === 'WhatsApp' ? __('WhatsApp settings') : __('Connect Instagram')"
          @click="openSettings"
        />
      </div>
    </div>
    <MonetaMarca class="h-40" />
  </div>

  <!-- Modelo do Chatwoot (MIT): conversas à esquerda, conversa no meio, painel do contato à direita -->
  <div v-else class="panda-canvas flex min-h-0 flex-1 overflow-hidden">
    <!-- lista -->
    <div class="min-h-0 w-full shrink-0 flex-col border-r border-outline-gray-1 bg-surface-base md:w-[21rem]" :class="current ? 'hidden md:flex' : 'flex'">
      <div class="border-b border-outline-gray-1 p-3">
        <div class="mb-2 flex items-center justify-between">
          <h2 class="text-xl-semibold text-ink-gray-9">{{ __('Conversations') }}</h2>
          <span v-if="list.some((c) => c.unread)" class="panda-count !bg-[var(--panda-primary-soft)]">{{ list.filter((c) => c.unread).length }} {{ __('unread') }}</span>
        </div>
        <label class="panda-search !h-10">
          <LucideSearch class="h-4 w-4 shrink-0 text-ink-gray-6" />
          <input v-model="filter" type="text" :placeholder="__('Search conversations')" />
        </label>
      </div>
      <div v-if="!shown.length" class="p-6 text-center text-base text-ink-gray-6">
        {{ list.length ? __('No conversations found') : __('No conversations yet. They appear here when a contact writes to you.') }}
        <MonetaMarca class="mx-auto mt-6 h-28" />
      </div>
      <div class="min-h-0 flex-1 overflow-y-auto">
        <div
          v-for="c in shown"
          :key="c.name"
          class="panda-conv-row"
          :class="current?.name === c.name && 'panda-conv-row-active'"
          @click="openConv(c.name)"
        >
          <img v-if="c.image" :src="c.image" class="h-11 w-11 shrink-0 rounded-full object-cover" />
          <div v-else class="grid h-11 w-11 shrink-0 place-items-center rounded-full bg-surface-gray-3 text-lg-semibold text-ink-gray-7">{{ initial(c) }}</div>
          <div class="min-w-0 flex-1">
            <div class="flex items-baseline justify-between gap-2">
              <span class="truncate text-base text-ink-gray-9" :class="c.unread ? 'font-bold' : 'font-medium'">{{ c.contact_name || c.title }}</span>
              <span class="shrink-0 text-sm" :class="c.unread ? 'font-semibold text-[var(--panda-accent)]' : 'text-ink-gray-6'">{{ short(c.last_at) }}</span>
            </div>
            <div class="mt-0.5 flex items-center justify-between gap-2">
              <span class="truncate text-sm" :class="c.unread ? 'font-medium text-ink-gray-9' : 'text-ink-gray-6'">{{ c.last_message }}</span>
              <span v-if="c.unread" class="grid h-5 min-w-5 shrink-0 place-items-center rounded-full bg-[var(--panda-primary)] px-1.5 text-xs font-semibold text-[var(--panda-on-primary)]">{{ c.unread }}</span>
            </div>
            <div v-if="c.is_supplier || c.deal_name" class="mt-1 flex flex-wrap gap-1">
              <span v-if="c.is_supplier" class="rounded-full bg-surface-green-2 px-2 py-0.5 text-xs text-ink-green-9">{{ __('Supplier') }}</span>
              <span v-if="c.deal_name" class="truncate rounded-full bg-surface-gray-2 px-2 py-0.5 text-xs text-ink-gray-7">{{ c.deal_name }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- conversa -->
    <div v-if="current" class="min-h-0 min-w-0 flex-1 flex-col" :class="showPanel ? 'hidden lg:flex' : 'flex'">
      <div class="flex items-center gap-3 border-b border-outline-gray-1 bg-surface-base px-3 py-2.5">
        <button class="panda-icon-btn md:hidden" :title="__('Back')" @click="current = null"><LucideArrowLeft class="h-5 w-5" /></button>
        <img v-if="head.image" :src="head.image" class="h-10 w-10 shrink-0 rounded-full object-cover" />
        <div v-else class="grid h-10 w-10 shrink-0 place-items-center rounded-full bg-surface-gray-3 text-lg-semibold text-ink-gray-7">{{ initial(head.name ? head : current) }}</div>
        <div class="min-w-0 flex-1">
          <div class="truncate text-lg-semibold text-ink-gray-9">{{ head.contact_name || current.title }}</div>
          <div class="truncate text-sm text-ink-gray-6">
            {{ channel }}<span v-if="head.deal_name"> · {{ __('Project') }}: {{ head.deal_name }}</span>
          </div>
        </div>
        <button class="panda-tool" :class="showPanel && 'panda-tool-primary'" @click="showPanel = !showPanel">
          <LucidePanelRight class="h-5 w-5" /><span class="hidden sm:inline">{{ __('Contact details') }}</span>
        </button>
      </div>
      <div ref="box" class="min-h-0 flex-1 space-y-2 overflow-y-auto px-4 py-4">
        <template v-for="(m, i) in messages" :key="m.name">
          <div v-if="i === 0 || m.sent_at.slice(0, 10) !== messages[i - 1].sent_at.slice(0, 10)" class="flex justify-center py-2">
            <span class="rounded-full bg-surface-base px-3 py-1 text-sm text-ink-gray-6 shadow-sm">{{ dayLabel(m.sent_at) }}</span>
          </div>
          <div class="flex" :class="m.direction === 'Out' ? 'justify-end' : 'justify-start'">
            <div class="panda-bubble" :class="m.direction === 'Out' ? 'panda-bubble-out' : 'panda-bubble-in'">
              {{ m.text }}
              <div class="mt-1 flex items-center justify-end gap-1 text-xs opacity-80">
                {{ hour(m.sent_at) }}
                <template v-if="m.direction === 'Out'">
                  <span v-if="m.status === 'Failed'" class="rounded bg-white px-1 font-semibold text-red-600">{{ __('Failed to send') }}</span>
                  <LucideCheck v-else class="h-3.5 w-3.5" />
                </template>
              </div>
            </div>
          </div>
        </template>
      </div>
      <div class="border-t border-outline-gray-1 bg-surface-base p-3">
        <div class="flex items-end gap-2 rounded-2xl border border-outline-gray-2 bg-surface-base p-2 focus-within:border-[var(--panda-primary)]">
          <textarea
            v-model="text"
            rows="2"
            class="max-h-40 min-h-[3rem] flex-1 resize-none border-0 bg-transparent px-2 py-1 text-base text-ink-gray-9 placeholder:text-ink-gray-5 focus:outline-none focus:ring-0"
            :placeholder="__('Type a message')"
            @keydown.enter="onEnter"
          />
          <button class="panda-btn-primary" :disabled="busy || !text.trim()" @click="send"><LucideSend class="h-5 w-5" />{{ __('Send') }}</button>
        </div>
        <div class="mt-1 px-2 text-xs text-ink-gray-5">{{ __('Enter sends · Shift+Enter breaks the line') }}</div>
      </div>
    </div>
    <div v-else class="hidden flex-1 flex-col items-center justify-center gap-3 text-base text-ink-gray-6 md:flex">
      {{ __('Select a conversation') }}
      <MonetaMarca class="mt-2 h-52" />
    </div>

    <!-- painel do contato -->
    <ChatContactPanel
      v-if="current && showPanel"
      class="w-full shrink-0 lg:w-[22rem]"
      :conversation="current.name"
      :tick="tick"
      @changed="refresh"
      @close="showPanel = false"
      @link-deal="openLink"
    />
  </div>

  <Dialog v-model:open="qrDialog" :size="'sm'">
    <template #body>
      <div class="bg-surface-elevation-1 px-4 pb-6 pt-5 text-center sm:px-6">
        <h3 class="mb-3 text-2xl-semibold text-ink-gray-9">{{ __('Read the QR Code') }}</h3>
        <img v-if="qr" :src="qr.startsWith('data:') ? qr : 'data:image/png;base64,' + qr" class="mx-auto h-56 w-56 rounded border bg-white p-2" />
        <p class="mt-2 text-xs text-ink-gray-6">{{ __('On your phone: WhatsApp > Linked devices > Link a device, then read this code.') }}</p>
      </div>
    </template>
  </Dialog>

  <Dialog v-model:open="linkDialog" :size="'md'">
    <template #body>
      <div class="bg-surface-elevation-1 px-4 pb-4 pt-5 sm:px-6">
        <h3 class="mb-4 text-2xl-semibold text-ink-gray-9">{{ __('Link to project') }}</h3>
        <FormControl v-model="pickDeal" type="select" :options="dealOptions" :label="__('Project')" />
      </div>
      <div class="flex flex-row-reverse gap-2 px-4 pb-6 pt-3 sm:px-6">
        <Button variant="solid" size="md" :label="__('Save')" @click="saveLink" />
        <Button size="md" :label="__('Cancel')" @click="linkDialog = false" />
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import MonetaMarca from '@/components/MonetaMarca.vue'
import LayoutHeader from '@/components/LayoutHeader.vue'
import ChatContactPanel from '@/components/ChatContactPanel.vue'
import { Breadcrumbs, Button, Dialog, FormControl, call, toast } from 'frappe-ui'
import { globalStore } from '@/stores/global'
import { showSettings, activeSettingsPage } from '@/composables/settings'
import { useStorage } from '@vueuse/core'
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'

const props = defineProps({ channel: { type: String, required: true } })
const route = useRoute()
const { $socket } = globalStore()

const list = ref([])
const current = ref(null)
const messages = ref([])
const text = ref('')
const busy = ref(false)
const box = ref(null)
const filter = ref('')
const showPanel = useStorage('pandaChatPanel', window.innerWidth >= 1024)
const tick = ref(0) // avisa o painel para reler o cartão (chegou mensagem nova)
const linkDialog = ref(false)
const pickDeal = ref('')
const deals = ref([])
const status = ref(null)
const syncing = ref(false)

const shown = computed(() => {
  const q = filter.value.trim().toLowerCase()
  return q ? list.value.filter((c) => [c.contact_name, c.title, c.last_message].some((t) => (t || '').toLowerCase().includes(q))) : list.value
})
const head = computed(() => list.value.find((c) => c.name === current.value?.name) || {})
const initial = (c) => ((c.contact_name || c.title || '?').trim().charAt(0) || '?').toUpperCase()
const asDate = (d) => new Date(d.replace(' ', 'T'))
const hour = (d) => (d ? d.slice(11, 16) : '')
const short = (d) => {
  if (!d) return ''
  return asDate(d).toDateString() === new Date().toDateString() ? d.slice(11, 16) : asDate(d).toLocaleDateString('pt-BR', { day: '2-digit', month: '2-digit' })
}
const dayLabel = (d) => {
  const x = asDate(d).toDateString()
  const hoje = new Date()
  const ontem = new Date(hoje.getFullYear(), hoje.getMonth(), hoje.getDate() - 1)
  if (x === hoje.toDateString()) return __('Today')
  if (x === ontem.toDateString()) return __('Yesterday')
  return asDate(d).toLocaleDateString('pt-BR', { day: '2-digit', month: 'long', year: 'numeric' })
}

async function syncNow(manual = false) {
  if (props.channel !== 'WhatsApp' || syncing.value) return
  syncing.value = true
  try {
    const r = await call('crm.panda.chat.wa_sync')
    if (manual) toast.success(r.new ? `${r.new} ${__('new messages')}` : __('No new messages'))
    await loadList()
  } catch (e) {
    if (manual) toast.error(msg(e))
  } finally {
    syncing.value = false
  }
}
const qrDialog = ref(false)
const qr = ref('')
const connecting = ref(false)
const notConnected = computed(() => status.value && !status.value.connected && !list.value.length)
async function loadStatus() {
  status.value = await call('crm.panda.chat.channel_status', { channel: props.channel })
}
function openSettings() {
  showSettings.value = true
  activeSettingsPage.value = __('Connections')
}
async function connectWa() {
  connecting.value = true
  try {
    const r = await call('crm.panda.chat.wa_connect')
    if (r.qr) {
      qr.value = r.qr
      qrDialog.value = true
      pollStatus()
    } else await loadStatus()
  } catch (e) {
    toast.error(msg(e))
  } finally {
    connecting.value = false
  }
}
let poll
function pollStatus() {
  clearInterval(poll)
  let n = 0
  poll = setInterval(async () => {
    n++
    try {
      const r = await call('crm.panda.chat.wa_state')
      if (r.status === 'conectado' || n > 40) {
        clearInterval(poll)
        qrDialog.value = false
        await loadStatus()
        if (r.status === 'conectado') toast.success(__('WhatsApp connected'))
      }
    } catch {
      clearInterval(poll)
    }
  }, 3000)
}
const msg = (e) => e?.messages?.[0] || e?.message || String(e)

const dealOptions = computed(() => [{ label: '—', value: '' }, ...deals.value.map((d) => ({ label: d.project_name || d.name, value: d.name }))])

async function loadList() {
  list.value = await call('crm.panda.chat.get_conversations', { channel: props.channel })
}
async function loadThread(name, scroll = true) {
  const r = await call('crm.panda.chat.get_thread', { conversation: name })
  current.value = r.conversation
  messages.value = r.messages
  if (scroll) {
    await nextTick()
    if (box.value) box.value.scrollTop = box.value.scrollHeight
  }
  loadList()
}
async function openConv(name) {
  await loadThread(name)
  tick.value++
}
// O painel mudou algo (vínculo, cadastro, pedido enviado): relê a conversa sem pedir o cartão de novo.
const refresh = () => current.value && loadThread(current.value.name)

function onEnter(e) {
  if (e.shiftKey) return
  e.preventDefault()
  send()
}
async function send() {
  if (!text.value.trim() || busy.value) return
  busy.value = true
  try {
    await call('crm.panda.chat.send_message', { conversation: current.value.name, text: text.value })
    text.value = ''
  } catch (e) {
    toast.error(msg(e))
  } finally {
    busy.value = false
    loadThread(current.value.name)
  }
}
async function openLink() {
  deals.value = await call('frappe.client.get_list', { doctype: 'CRM Deal', fields: ['name', 'project_name'], limit_page_length: 200 })
  pickDeal.value = current.value.deal || ''
  linkDialog.value = true
}
async function saveLink() {
  try {
    await call('crm.panda.chat.link_conversation', { conversation: current.value.name, contact: current.value.contact || null, deal: pickDeal.value || null })
    linkDialog.value = false
    openConv(current.value.name)
  } catch (e) {
    toast.error(msg(e))
  }
}

function onNew(d) {
  loadList()
  if (current.value && d?.conversation === current.value.name) openConv(current.value.name)
  else toast.info(__('New message'))
}
onMounted(async () => {
  loadList()
  await loadStatus()
  if (route.query.conversa) openConv(String(route.query.conversa))
  syncNow()
  $socket.on('panda_chat', onNew)
})
onUnmounted(() => {
  $socket.off('panda_chat', onNew)
  clearInterval(poll)
})
watch(() => props.channel, () => {
  current.value = null
  loadList()
  loadStatus()
})
</script>
