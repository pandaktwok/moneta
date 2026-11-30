<template>
  <!-- Tela de e-mail no estilo do Mailflare (AGPL-3.0, github.com/hieunc229/mailflare):
       pastas à esquerda, lista no meio, leitura à direita e janela flutuante para escrever.
       Os dados continuam vindo do Frappe (Email Account / Communication). -->
  <LayoutHeader>
    <template #left-header>
      <Breadcrumbs :items="[{ label: __('Email'), route: { name: 'Inbox' } }]" />
    </template>
    <template #right-header>
      <Button variant="ghost" :loading="syncing" :label="__('Check for new email')" @click="syncNow(true)">
        <template #prefix><LucideRefreshCw class="h-4 w-4" /></template>
      </Button>
      <Dropdown :options="gearOptions" placement="right">
        <Button variant="ghost" :label="__('Email accounts')">
          <template #prefix><LucideSettings class="h-4 w-4" /></template>
        </Button>
      </Dropdown>
    </template>
  </LayoutHeader>

  <div v-if="accounts && !accounts.accounts.length" class="panda-canvas flex min-h-0 flex-1 flex-col items-center justify-center gap-8 p-6">
    <div class="panda-card max-w-md p-8 text-center">
      <LucideMailPlus class="mx-auto h-10 w-10 text-[var(--panda-accent)]" />
      <h2 class="mt-3 text-xl-semibold text-ink-gray-9">{{ __('No email account connected') }}</h2>
      <p class="mt-2 text-p-base text-ink-gray-7">{{ __('Add a Hostinger, Gmail or Outlook account to read and send email here.') }}</p>
      <button class="panda-btn-primary mx-auto mt-5" @click="addAccount">
        <LucidePlus class="h-5 w-5" />{{ __('Add new account') }}
      </button>
    </div>
    <MonetaMarca class="h-40" />
  </div>

  <div v-else class="panda-canvas flex min-h-0 flex-1 flex-col gap-3 p-3 md:flex-row">
    <!-- Coluna 1: escrever, pastas e caixas -->
    <aside class="flex shrink-0 flex-col gap-3 md:w-52 md:overflow-y-auto xl:w-60" :class="selected ? 'hidden md:flex' : 'flex'">
      <button class="panda-compose" :disabled="!accounts?.can_send?.length" @click="openCompose()">
        <LucideMailPlus class="h-5 w-5" />{{ __('Compose') }}
      </button>

      <nav class="flex gap-1 overflow-x-auto md:flex-col md:overflow-visible">
        <button
          v-for="f in folders"
          :key="f.key"
          class="panda-nav-item"
          :class="folder === f.key && 'panda-nav-item-active'"
          @click="pick(account, f.key)"
        >
          <component :is="f.icon" class="h-5 w-5 shrink-0" />
          <span class="min-w-0 flex-1 truncate text-left">{{ f.label }}</span>
          <span v-if="f.count" class="panda-count">{{ f.count }}</span>
        </button>
      </nav>

      <div class="hidden md:block">
        <div class="flex items-center justify-between px-3 pb-1 pt-2">
          <span class="text-xs-semibold uppercase tracking-wide text-ink-gray-6">{{ __('Mailboxes') }}</span>
          <button class="panda-icon-btn !h-7 !w-7" :title="__('Add new account')" @click="addAccount">
            <LucidePlus class="h-4 w-4" />
          </button>
        </div>
        <button class="panda-nav-item" :class="!account && 'panda-nav-item-active'" @click="pick(null, folder)">
          <LucideInbox class="h-5 w-5 shrink-0" />
          <span class="min-w-0 flex-1 truncate text-left">{{ __('All inboxes') }}</span>
          <span v-if="accounts?.total_unread" class="panda-count">{{ accounts.total_unread }}</span>
        </button>
        <button
          v-for="(a, i) in accounts?.accounts"
          :key="a.name"
          class="panda-nav-item"
          :class="account === a.name && 'panda-nav-item-active'"
          :title="a.email_id"
          @click="pick(a.name, folder)"
        >
          <i class="mx-1 h-3 w-3 shrink-0 rounded-full" :style="{ background: color(i) }" />
          <span class="min-w-0 flex-1 text-left">
            <span class="block truncate">{{ a.email_account_name || a.email_id }}</span>
            <span class="block truncate text-xs text-ink-gray-6">{{ a.email_id }}</span>
          </span>
          <span v-if="a.unread" class="panda-count">{{ a.unread }}</span>
        </button>
      </div>

      <!-- No celular as caixas viram um seletor -->
      <FormControl
        v-if="accounts?.accounts?.length > 1"
        class="md:hidden"
        type="select"
        :modelValue="account || ''"
        :options="[{ label: __('All inboxes'), value: '' }, ...accounts.accounts.map((a) => ({ label: a.email_account_name || a.email_id, value: a.name }))]"
        @update:modelValue="(v) => pick(v || null, folder)"
      />
    </aside>

    <!-- Coluna 2: lista -->
    <section class="panda-card flex min-h-0 min-w-0 flex-1 flex-col md:w-80 md:flex-none xl:w-[26rem]" :class="selected ? 'hidden md:flex' : 'flex'">
      <div class="border-b border-outline-gray-1 p-3">
        <label class="panda-search">
          <LucideSearch class="h-5 w-5 shrink-0 text-ink-gray-6" />
          <input v-model="search" type="text" :placeholder="__('Search mail')" @keyup.enter="loadMessages" />
          <button v-if="search" class="panda-icon-btn !h-7 !w-7" :title="__('Clear')" @click="search = ''; loadMessages()">
            <LucideX class="h-4 w-4" />
          </button>
        </label>
      </div>
      <div class="flex min-h-12 items-center gap-2 border-b border-outline-gray-1 px-3 py-1.5">
        <input type="checkbox" class="panda-check" :checked="allChecked" :title="__('Select all')" @change="toggleAll" />
        <template v-if="checked.size">
          <span class="text-sm text-ink-gray-7">{{ checked.size }} {{ __('selected') }}</span>
          <div class="ml-auto flex items-center gap-1">
            <button v-for="b in bulkActions" :key="b.action" class="panda-icon-btn" :title="b.label" @click="flag([...checked], b.action)">
              <component :is="b.icon" class="h-5 w-5" />
            </button>
          </div>
        </template>
        <template v-else>
          <span class="text-base-medium text-ink-gray-8">{{ folderLabel }}</span>
          <span class="ml-auto text-sm text-ink-gray-6">{{ messages.length ? `1 – ${messages.length}` : '' }}</span>
        </template>
      </div>
      <div class="min-h-0 flex-1 overflow-y-auto">
        <div v-if="loading && !messages.length" class="p-6 text-center text-base text-ink-gray-5">{{ __('Loading...') }}</div>
        <div v-else-if="!messages.length" class="flex flex-col items-center gap-2 p-10 text-center text-base text-ink-gray-6">
          {{ __('No messages') }}
          <MonetaMarca class="mt-3 h-28" />
        </div>
        <div
          v-for="m in messages"
          :key="m.name"
          class="panda-mail-row"
          :class="[selected?.name === m.name && 'panda-mail-row-active', !m.seen && 'panda-mail-row-unread']"
          @click="read(m)"
        >
          <div class="flex flex-col items-center gap-2 pt-0.5" @click.stop>
            <input type="checkbox" class="panda-check" :checked="checked.has(m.name)" @change="toggleCheck(m.name)" />
            <button :title="m.starred ? __('Remove star') : __('Add star')" @click="flag([m.name], m.starred ? 'unstar' : 'star')">
              <LucideStar class="h-5 w-5" :class="m.starred ? 'fill-amber-400 text-amber-400' : 'text-ink-gray-4 hover:text-ink-gray-7'" />
            </button>
          </div>
          <div class="min-w-0 flex-1">
            <div class="flex items-baseline gap-2">
              <span class="min-w-0 flex-1 truncate text-base" :class="m.seen ? 'text-ink-gray-8' : 'font-bold text-ink-gray-9'">
                {{ m.sent ? `${__('To')}: ${m.to}` : m.from }}
              </span>
              <span class="shrink-0 text-sm" :class="m.seen ? 'text-ink-gray-6' : 'font-semibold text-[var(--panda-accent)]'">{{ when(m.date) }}</span>
            </div>
            <div class="mt-1 flex items-center gap-2">
              <span class="min-w-0 flex-1 truncate text-base" :class="m.seen ? 'text-ink-gray-7' : 'font-semibold text-ink-gray-9'">{{ m.subject }}</span>
              <LucidePaperclip v-if="m.has_attachment" class="h-4 w-4 shrink-0 text-ink-gray-6" />
              <i v-if="!m.seen" class="h-2.5 w-2.5 shrink-0 rounded-full bg-[var(--panda-primary)]" />
            </div>
            <div class="mt-1 truncate text-sm text-ink-gray-6">{{ m.preview }}</div>
            <div v-if="!account && accounts?.accounts?.length > 1" class="mt-1.5 flex">
              <span class="flex items-center gap-1.5 rounded-full bg-surface-gray-2 px-2 py-0.5 text-xs text-ink-gray-7">
                <i class="h-2 w-2 rounded-full" :style="{ background: colorOf(m.account) }" />{{ m.account_name }}
              </span>
            </div>
          </div>
        </div>
        <div v-if="messages.length && messages.length % 50 === 0" class="p-3 text-center">
          <Button size="md" :label="__('Load more')" @click="loadMore" />
        </div>
      </div>
    </section>

    <!-- Coluna 3: leitura -->
    <section class="panda-card min-h-0 min-w-0 flex-1 flex-col overflow-hidden" :class="selected ? 'flex' : 'hidden md:flex'">
      <div v-if="!detail" class="flex flex-1 flex-col items-center justify-center gap-3 p-8 text-center text-base text-ink-gray-6">
        {{ __('Select a message') }}
        <MonetaMarca class="mt-2 h-52" />
      </div>
      <template v-else>
        <div class="flex flex-wrap items-center gap-1.5 border-b border-outline-gray-1 px-3 py-2">
          <button class="panda-tool md:hidden" @click="closeReader"><LucideArrowLeft class="h-5 w-5" />{{ __('Back') }}</button>
          <button class="panda-tool panda-tool-primary" @click="openCompose(detail)"><LucideReply class="h-5 w-5" />{{ __('Reply to email') }}</button>
          <button class="panda-tool" @click="openCompose(detail, true)"><LucideForward class="h-5 w-5" />{{ __('Forward') }}</button>
          <span class="mx-1 hidden h-6 w-px bg-outline-gray-2 sm:block" />
          <button v-if="inTrashOrSpam || detail.archived" class="panda-tool" @click="flagDetail('inbox')"><LucideInbox class="h-5 w-5" />{{ __('Move to inbox') }}</button>
          <button v-if="!inTrashOrSpam && !detail.archived" class="panda-tool" @click="flagDetail('archive')"><LucideArchive class="h-5 w-5" />{{ __('Archive') }}</button>
          <button v-if="detail.status !== 'Spam'" class="panda-tool" @click="flagDetail('spam')"><LucideShieldAlert class="h-5 w-5" />{{ __('Spam') }}</button>
          <button v-if="detail.status !== 'Trash'" class="panda-tool" @click="flagDetail('trash')"><LucideTrash2 class="h-5 w-5" />{{ __('Trash') }}</button>
          <button class="panda-tool" @click="markUnread"><LucideMail class="h-5 w-5" />{{ __('Mark unread') }}</button>
          <Dropdown class="ml-auto" :options="moreOptions" placement="right">
            <button class="panda-tool"><LucideEllipsisVertical class="h-5 w-5" />{{ __('More') }}</button>
          </Dropdown>
        </div>

        <div class="min-h-0 flex-1 overflow-y-auto px-5 py-4">
          <div class="flex items-start gap-3">
            <h2 class="min-w-0 flex-1 text-2xl-semibold leading-snug text-ink-gray-9">{{ detail.subject || __('(no subject)') }}</h2>
            <button class="panda-icon-btn" :title="detail.starred ? __('Remove star') : __('Add star')" @click="flagDetail(detail.starred ? 'unstar' : 'star')">
              <LucideStar class="h-6 w-6" :class="detail.starred ? 'fill-amber-400 text-amber-400' : 'text-ink-gray-5'" />
            </button>
          </div>

          <div class="mt-4 flex items-start gap-3">
            <div class="grid h-11 w-11 shrink-0 place-items-center rounded-full text-lg-semibold text-white" :style="{ background: colorOf(detail.account) }">
              {{ (detail.from || '?').trim().charAt(0).toUpperCase() }}
            </div>
            <div class="min-w-0 flex-1">
              <div class="flex flex-wrap items-baseline gap-x-2">
                <span class="text-lg-semibold text-ink-gray-9">{{ detail.from }}</span>
                <span class="text-sm text-ink-gray-6">&lt;{{ detail.sender }}&gt;</span>
              </div>
              <div class="mt-0.5 text-sm text-ink-gray-7">
                {{ __('To') }}: {{ detail.to }}<span v-if="detail.cc"> · Cc: {{ detail.cc }}</span>
              </div>
              <div class="mt-0.5 text-sm text-ink-gray-6">{{ fullDate(detail.date) }}</div>
            </div>
          </div>

          <div v-if="detail.deal || detail.contacts?.length" class="mt-3 flex flex-wrap gap-2">
            <router-link v-if="detail.deal" :to="{ name: 'Deal', params: { dealId: detail.deal } }" class="panda-chip">
              <LucideFolderKanban class="h-4 w-4" />{{ __('Project') }}: {{ detail.deal_name || detail.deal }}
            </router-link>
            <span v-for="c in detail.contacts" :key="c" class="panda-chip"><LucideUser class="h-4 w-4" />{{ c }}</span>
          </div>

          <div class="email-body prose mt-5 max-w-none border-t border-outline-gray-1 pt-5 text-base text-ink-gray-9" v-html="detail.content" />

          <div v-if="detail.attachments?.length" class="mt-5 border-t border-outline-gray-1 pt-4">
            <div class="mb-2 text-sm-semibold text-ink-gray-7">{{ __('Attachments') }} ({{ detail.attachments.length }})</div>
            <div class="flex flex-wrap gap-2">
              <a v-for="a in detail.attachments" :key="a.name" :href="a.file_url" download class="panda-chip hover:bg-surface-gray-3">
                <LucidePaperclip class="h-4 w-4" />{{ a.file_name }}
              </a>
            </div>
          </div>
        </div>
      </template>
    </section>
  </div>

  <!-- Janela flutuante para escrever / responder (De: define a conta) -->
  <div v-if="composeOpen" class="panda-composer" :class="composeMin && 'panda-composer-min'">
    <div class="flex cursor-pointer items-center gap-2 bg-[#202124] px-4 py-3 text-white" @click="composeMin = !composeMin">
      <span class="min-w-0 flex-1 truncate text-base-semibold">{{ compose.subject || __('New message') }}</span>
      <button class="rounded p-1 hover:bg-white/20" :title="composeMin ? __('Expand') : __('Minimize')" @click.stop="composeMin = !composeMin">
        <LucideChevronUp v-if="composeMin" class="h-5 w-5" /><LucideMinus v-else class="h-5 w-5" />
      </button>
      <button class="rounded p-1 hover:bg-white/20" :title="__('Close')" @click.stop="composeOpen = false"><LucideX class="h-5 w-5" /></button>
    </div>
    <div v-show="!composeMin" class="flex min-h-0 flex-1 flex-col">
      <label class="panda-compose-field">
        <span>{{ __('From') }}</span>
        <select v-model="compose.from_account">
          <option v-for="o in fromOptions" :key="o.value" :value="o.value">{{ o.label }}</option>
        </select>
      </label>
      <label class="panda-compose-field">
        <span>{{ __('To') }}</span>
        <input v-model="compose.to" type="text" :placeholder="__('name@example.com')" />
        <button v-if="!showCc" type="button" class="text-sm text-ink-gray-6 hover:text-ink-gray-9" @click="showCc = true">Cc</button>
      </label>
      <label v-if="showCc" class="panda-compose-field">
        <span>Cc</span>
        <input v-model="compose.cc" type="text" />
      </label>
      <label class="panda-compose-field">
        <span>{{ __('Subject') }}</span>
        <input v-model="compose.subject" type="text" />
      </label>
      <div class="min-h-0 flex-1 overflow-y-auto px-4 py-3">
        <TextEditor
          :key="composeKey"
          :content="compose.content"
          :fixedMenu="true"
          :placeholder="__('Write your message...')"
          editorClass="email-body prose max-w-none min-h-[10rem] text-base text-ink-gray-9 focus:outline-none"
          @change="(v) => (compose.content = v)"
        />
      </div>
      <ErrorMessage v-if="error" class="px-4 pb-2" :message="error" />
      <div class="flex items-center gap-2 border-t border-outline-gray-1 px-4 py-3">
        <button class="panda-btn-primary" :disabled="busy" @click="sendMail">
          <LucideSend class="h-5 w-5" />{{ busy ? __('Sending...') : __('Send') }}
        </button>
        <button class="panda-icon-btn ml-auto" :title="__('Discard')" @click="composeOpen = false"><LucideTrash2 class="h-5 w-5" /></button>
      </div>
    </div>
  </div>

  <!-- Vincular a projeto -->
  <Dialog v-model:open="linkDialog" :size="'md'">
    <template #body>
      <div class="bg-surface-elevation-1 px-4 pb-4 pt-5 sm:px-6">
        <h3 class="mb-4 text-2xl-semibold text-ink-gray-9">{{ __('Link to project') }}</h3>
        <FormControl v-model="pickDeal" type="select" :options="dealOptions" :label="__('Project')" />
      </div>
      <div class="flex flex-row-reverse gap-2 px-4 pb-6 pt-3 sm:px-6">
        <Button variant="solid" :label="__('Save')" :loading="busy" @click="saveLink" />
        <Button :label="__('Cancel')" @click="linkDialog = false" />
      </div>
    </template>
  </Dialog>

  <!-- Criar tarefa -->
  <Dialog v-model:open="taskDialog" :size="'md'">
    <template #body>
      <div class="bg-surface-elevation-1 px-4 pb-4 pt-5 sm:px-6">
        <h3 class="mb-4 text-2xl-semibold text-ink-gray-9">{{ __('Create task') }}</h3>
        <div class="flex flex-col gap-3">
          <FormControl v-model="pickDeal" type="select" :options="dealOptions" :label="__('Project')" />
          <div>
            <div class="mb-1.5 text-xs text-ink-gray-5">{{ __('Due Date') }}</div>
            <DatePicker :value="taskDue" :format="dateFormat" @change="(v) => (taskDue = v)" />
          </div>
        </div>
      </div>
      <div class="flex flex-row-reverse gap-2 px-4 pb-6 pt-3 sm:px-6">
        <Button variant="solid" :label="__('Create task')" :loading="busy" @click="saveTask" />
        <Button :label="__('Cancel')" @click="taskDialog = false" />
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import MonetaMarca from '@/components/MonetaMarca.vue'
import LayoutHeader from '@/components/LayoutHeader.vue'
import { getFormat } from '@/utils'
import { Breadcrumbs, Button, Dropdown, call, DatePicker, Dialog, ErrorMessage, FormControl, TextEditor, toast } from 'frappe-ui'
import { showSettings, activeSettingsPage } from '@/composables/settings'
import LucideInbox from '~icons/lucide/inbox'
import LucideStar from '~icons/lucide/star'
import LucideSend from '~icons/lucide/send'
import LucideArchive from '~icons/lucide/archive'
import LucideShieldAlert from '~icons/lucide/shield-alert'
import LucideTrash2 from '~icons/lucide/trash-2'
import LucideMail from '~icons/lucide/mail'
import LucideMailOpen from '~icons/lucide/mail-open'
import { computed, onMounted, reactive, ref } from 'vue'

const palette = ['#86641F', '#16a34a', '#ea580c', '#9333ea', '#0891b2', '#db2777', '#4b5563']
const dateFormat = getFormat('', '', true, false, false)
const accounts = ref(null)
function addAccount() {
  showSettings.value = true
  activeSettingsPage.value = __('Accounts')
}
const gearOptions = [
  { label: __('Add new account'), icon: 'lucide-plus', onClick: addAccount },
  { label: __('Manage accounts'), icon: 'lucide-settings', onClick: addAccount },
]
const messages = ref([])
const account = ref(null)
const folder = ref('Received')
const search = ref('')
const selected = ref(null)
const detail = ref(null)
const loading = ref(false)
const busy = ref(false)
const error = ref('')
const checked = ref(new Set())

const folders = computed(() => [
  { key: 'Received', label: __('Inbox'), icon: LucideInbox, count: account.value ? accounts.value?.accounts.find((a) => a.name === account.value)?.unread : accounts.value?.total_unread },
  { key: 'Starred', label: __('Starred'), icon: LucideStar },
  { key: 'Sent', label: __('Sent'), icon: LucideSend },
  { key: 'Archived', label: __('Archived'), icon: LucideArchive },
  { key: 'Spam', label: __('Spam'), icon: LucideShieldAlert, count: accounts.value?.counts?.Spam },
  { key: 'Trash', label: __('Trash'), icon: LucideTrash2 },
])
const folderLabel = computed(() => folders.value.find((f) => f.key === folder.value)?.label)
const inTrashOrSpam = computed(() => ['Spam', 'Trash'].includes(detail.value?.status))

const msg = (e) => e?.messages?.[0] || e?.message || String(e)
const idx = (name) => (accounts.value?.accounts || []).findIndex((a) => a.name === name)
const color = (i) => palette[i % palette.length]
const colorOf = (name) => color(Math.max(idx(name), 0))
const pad = (n) => String(n).padStart(2, '0')
const when = (d) => {
  const x = new Date(d.replace(' ', 'T'))
  const hoje = new Date()
  return x.toDateString() === hoje.toDateString() ? d.slice(11, 16) : `${pad(x.getDate())}/${pad(x.getMonth() + 1)}${x.getFullYear() === hoje.getFullYear() ? '' : '/' + x.getFullYear()}`
}
const fullDate = (d) => {
  const x = new Date(d.replace(' ', 'T'))
  return `${pad(x.getDate())}/${pad(x.getMonth() + 1)}/${x.getFullYear()} ${d.slice(11, 16)}`
}

async function loadAccounts() {
  accounts.value = await call('crm.panda.inbox.get_accounts')
}
const query = (start) => ({ account: account.value, folder: folder.value, search: search.value || null, start })
async function loadMessages() {
  loading.value = true
  try {
    messages.value = await call('crm.panda.inbox.get_messages', query(0))
    checked.value = new Set()
  } finally {
    loading.value = false
  }
}
async function loadMore() {
  const more = await call('crm.panda.inbox.get_messages', query(messages.value.length))
  messages.value = [...messages.value, ...more]
}
function closeReader() {
  selected.value = null
  detail.value = null
}
function pick(a, f) {
  account.value = a
  folder.value = f
  closeReader()
  loadMessages()
}
async function read(m) {
  selected.value = m
  detail.value = await call('crm.panda.inbox.get_message', { name: m.name })
  if (!m.seen) {
    m.seen = true
    loadAccounts()
  }
}
async function markUnread() {
  await call('crm.panda.inbox.mark_unread', { name: detail.value.name })
  if (selected.value) selected.value.seen = false
  closeReader()
  loadAccounts()
}

// ---- seleção e ações (estrela, arquivo, spam, lixeira)
const allChecked = computed(() => messages.value.length > 0 && checked.value.size === messages.value.length)
function toggleCheck(name) {
  const s = new Set(checked.value)
  s.has(name) ? s.delete(name) : s.add(name)
  checked.value = s
}
function toggleAll() {
  checked.value = allChecked.value ? new Set() : new Set(messages.value.map((m) => m.name))
}
const bulkActions = computed(() => {
  const fora = ['Spam', 'Trash', 'Archived'].includes(folder.value)
  return [
    fora ? { action: 'inbox', label: __('Move to inbox'), icon: LucideInbox } : { action: 'archive', label: __('Archive'), icon: LucideArchive },
    folder.value !== 'Trash' && { action: 'trash', label: __('Trash'), icon: LucideTrash2 },
    { action: 'read', label: __('Mark as read'), icon: LucideMailOpen },
    { action: 'unread', label: __('Mark unread'), icon: LucideMail },
  ].filter(Boolean)
})
const done = { archive: __('Archived'), trash: __('Moved to trash'), spam: __('Marked as spam'), inbox: __('Moved to inbox') }
async function flag(names, action) {
  try {
    await call('crm.panda.inbox.set_flags', { names, action })
    if (action === 'star' || action === 'unstar') {
      messages.value.forEach((m) => names.includes(m.name) && (m.starred = action === 'star'))
      if (detail.value && names.includes(detail.value.name)) detail.value.starred = action === 'star'
      if (folder.value === 'Starred' && action === 'unstar') await loadMessages()
    } else {
      if (done[action]) toast.success(done[action])
      if (detail.value && names.includes(detail.value.name) && done[action]) closeReader()
      await loadMessages()
    }
    loadAccounts()
  } catch (e) {
    toast.error(msg(e))
  }
}
const flagDetail = (action) => flag([detail.value.name], action)

// ---- escrever
const composeOpen = ref(false)
const composeMin = ref(false)
const composeKey = ref(0)
const showCc = ref(false)
const compose = reactive({ from_account: '', to: '', cc: '', subject: '', content: '', reply_to: null })
const fromOptions = computed(() => (accounts.value?.can_send || []).map((a) => ({ label: `${a.email_account_name || a.email_id} <${a.email_id}>`, value: a.name })))
const esc = (t) => (t || '').replace(/&/g, '&amp;').replace(/</g, '&lt;')
function openCompose(orig, forward = false) {
  const padrao =
    orig?.account && accounts.value.can_send.some((a) => a.name === orig.account)
      ? orig.account
      : (account.value && accounts.value.can_send.find((a) => a.name === account.value)?.name) || accounts.value.can_send[0]?.name || ''
  Object.assign(compose, {
    from_account: padrao,
    to: orig && !forward ? (orig.sent_or_received === 'Sent' ? orig.to : orig.sender) : '',
    cc: '',
    subject: orig ? `${forward ? 'Enc: ' : 'Re: '}${(orig.subject || '').replace(/^(re|enc|fwd):\s*/i, '')}` : '',
    content:
      forward && orig
        ? `<p></p><p>---------- ${esc(__('Forwarded message'))} ----------<br>${esc(orig.from)} &lt;${esc(orig.sender)}&gt;<br>${esc(orig.subject)}</p>${orig.content || ''}`
        : '',
    reply_to: orig && !forward ? orig.name : null,
  })
  error.value = ''
  showCc.value = false
  composeMin.value = false
  composeKey.value++
  composeOpen.value = true
}
async function sendMail() {
  busy.value = true
  error.value = ''
  try {
    await call('crm.panda.inbox.send', { ...compose, cc: compose.cc || null })
    composeOpen.value = false
    toast.success(__('Email queued for sending'))
    if (folder.value === 'Sent') loadMessages()
  } catch (e) {
    error.value = msg(e)
  } finally {
    busy.value = false
  }
}

// ---- ações do leitor
const dealOptions = ref([{ label: __('No project'), value: '' }])
const pickDeal = ref('')
async function loadDeals() {
  const rows = await call('frappe.client.get_list', { doctype: 'CRM Deal', fields: ['name', 'project_name', 'organization'], limit_page_length: 200, order_by: 'modified desc' })
  dealOptions.value = [{ label: __('No project'), value: '' }, ...rows.map((r) => ({ label: r.project_name || r.organization || r.name, value: r.name }))]
}
async function createContact() {
  busy.value = true
  try {
    const c = await call('crm.panda.inbox.create_contact', { name: detail.value.name })
    toast.success(`${__('Contact')}: ${c}`)
    detail.value = await call('crm.panda.inbox.get_message', { name: detail.value.name })
  } catch (e) {
    toast.error(msg(e))
  } finally {
    busy.value = false
  }
}
const linkDialog = ref(false)
function openLink() {
  pickDeal.value = detail.value.deal || ''
  linkDialog.value = true
}
async function saveLink() {
  busy.value = true
  try {
    await call('crm.panda.inbox.link_deal', { name: detail.value.name, deal: pickDeal.value || null })
    linkDialog.value = false
    detail.value = await call('crm.panda.inbox.get_message', { name: detail.value.name })
  } catch (e) {
    toast.error(msg(e))
  } finally {
    busy.value = false
  }
}
const taskDialog = ref(false)
const taskDue = ref('')
function openTask() {
  pickDeal.value = detail.value.deal || ''
  taskDue.value = ''
  taskDialog.value = true
}
async function saveTask() {
  busy.value = true
  try {
    await call('crm.panda.inbox.create_task', { name: detail.value.name, deal: pickDeal.value || null, due_date: taskDue.value || null })
    taskDialog.value = false
    toast.success(__('Task created'))
  } catch (e) {
    toast.error(msg(e))
  } finally {
    busy.value = false
  }
}
const moreOptions = [
  { label: __('Create contact'), icon: 'lucide-user-plus', onClick: createContact },
  { label: __('Link to project'), icon: 'lucide-link', onClick: openLink },
  { label: __('Create task'), icon: 'lucide-list-checks', onClick: openTask },
]

const syncing = ref(false)
async function syncNow(manual = false) {
  if (syncing.value) return
  syncing.value = true
  try {
    const r = await call('crm.panda.inbox.sync', {})
    if (r.errors?.length) toast.error(r.errors.join('\n'))
    else if (manual) toast.success(__('Inbox updated'))
    await loadAccounts()
    await loadMessages()
  } catch (e) {
    toast.error(msg(e))
  } finally {
    syncing.value = false
  }
}
onMounted(async () => {
  await loadAccounts()
  await Promise.all([loadMessages(), loadDeals()])
  syncNow()
})
</script>
