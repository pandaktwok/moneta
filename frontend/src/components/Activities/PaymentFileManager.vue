<template>
  <!-- Gerenciador de arquivos dos pagamentos, com a cara de um gerenciador de arquivos
       (inspirado no SVAR File Manager, MIT): barra de ferramentas, caminho e lista em árvore.
       Mês (mais recente em cima) > Parcela > PDFs. As regras dos arquivos não mudam. -->
  <section class="panda-card overflow-hidden">
    <div class="flex flex-wrap items-center gap-2 border-b border-outline-gray-1 bg-surface-gray-1 px-3 py-2">
      <div class="flex min-w-0 flex-1 items-center gap-1.5 text-base-semibold text-ink-gray-9">
        <LucideHardDrive class="h-5 w-5 shrink-0 text-[var(--panda-primary)]" />
        <span>{{ __('Finance') }}</span>
        <LucideChevronRight class="h-4 w-4 text-ink-gray-5" />
        <span class="truncate text-ink-gray-7">{{ __('Payment files') }}</span>
      </div>
      <label class="panda-search !h-10 w-full bg-surface-base sm:w-64">
        <LucideSearch class="h-4 w-4 shrink-0 text-ink-gray-6" />
        <input v-model="search" type="text" :placeholder="__('Search files')" />
      </label>
      <button class="panda-tool" @click="toggleAll">
        <component :is="allOpen ? LucideChevronsDownUp : LucideChevronsUpDown" class="h-5 w-5" />
        {{ allOpen ? __('Collapse all') : __('Expand all') }}
      </button>
      <a :href="zipUrl()" class="panda-tool panda-tool-primary"><LucideDownload class="h-5 w-5" />{{ __('Download all (ZIP)') }}</a>
    </div>

    <div class="hidden grid-cols-[1fr_7rem_7rem_9rem] gap-3 border-b border-outline-gray-1 px-4 py-2 text-sm-semibold text-ink-gray-6 md:grid">
      <span>{{ __('Name') }}</span><span>{{ __('Size') }}</span><span>{{ __('Date') }}</span><span class="text-right">{{ __('Actions') }}</span>
    </div>

    <div v-if="!months.length" class="p-6 text-center text-base text-ink-gray-6">{{ __('No files found') }}</div>

    <div v-for="m in months" :key="m.key" class="border-b border-outline-gray-1 last:border-0">
      <!-- Mês -->
      <div class="flex cursor-pointer items-center gap-2 px-3 py-2.5 hover:bg-surface-gray-1" @click="toggle(m.key)">
        <LucideChevronRight class="h-5 w-5 shrink-0 text-ink-gray-6 transition-transform" :class="isOpen(m.key) && 'rotate-90'" />
        <component :is="isOpen(m.key) ? LucideFolderOpen : LucideFolder" class="h-6 w-6 shrink-0 fill-amber-200 text-amber-500" />
        <span class="text-lg-semibold capitalize text-ink-gray-9">{{ monthLabel(m.key) }}</span>
        <span class="panda-count !bg-surface-gray-2">{{ m.folders.length }} {{ m.folders.length === 1 ? __('installment') : __('installments') }}</span>
        <a :href="zipUrl(null, m.key)" class="panda-icon-btn ml-auto" :title="__('Download this month (ZIP)')" @click.stop><LucideDownload class="h-5 w-5" /></a>
      </div>

      <template v-if="isOpen(m.key)">
        <div v-for="f in m.folders" :key="f.line + f.number" class="border-t border-outline-gray-1">
          <!-- Parcela -->
          <div class="flex cursor-pointer items-center gap-2 py-2 pl-10 pr-3 hover:bg-surface-gray-1" @click="toggle(m.key + f.line + f.number)">
            <LucideChevronRight class="h-4 w-4 shrink-0 text-ink-gray-6 transition-transform" :class="!isClosed(m.key + f.line + f.number) && 'rotate-90'" />
            <LucideFolder class="h-5 w-5 shrink-0 fill-amber-100 text-amber-500" />
            <span class="min-w-0 truncate text-base-medium text-ink-gray-9">{{ f.supplier }} — {{ __('Installment') }} {{ f.number }}</span>
            <span class="hidden shrink-0 text-sm text-ink-gray-6 sm:inline">{{ f.files.length }} {{ f.files.length === 1 ? __('file') : __('files') }}</span>
            <div class="ml-auto flex shrink-0 items-center gap-1" @click.stop>
              <button
                v-if="f.files.some((x) => badges[x.name]?.status === 'Copied')"
                type="button"
                class="panda-tool !h-9 !px-2.5 !text-sm"
                :title="__('Open this folder in Google Drive')"
                :disabled="openingDrive === f.line + f.number"
                @click="$emit('open-drive', f)"
              >
                <GoogleLogo class="h-4 w-4" />Drive
              </button>
              <a :href="zipUrl(f)" class="panda-icon-btn" :title="__('Download this folder (ZIP)')"><LucideDownload class="h-5 w-5" /></a>
            </div>
          </div>

          <!-- Arquivos -->
          <template v-if="!isClosed(m.key + f.line + f.number)">
            <div
              v-for="x in f.files"
              :key="x.name"
              class="grid grid-cols-[1fr_auto] items-center gap-x-3 gap-y-1 border-t border-outline-gray-1 py-2 pl-[4.5rem] pr-3 hover:bg-surface-gray-1 md:grid-cols-[1fr_7rem_7rem_9rem]"
            >
              <a :href="fileUrl(x)" class="flex min-w-0 items-center gap-2 text-base text-ink-gray-9 hover:underline">
                <LucideFileText class="h-5 w-5 shrink-0 text-red-500" />
                <span class="truncate">{{ x.file_name }}</span>
                <span v-if="x.undone" class="shrink-0 rounded-full bg-surface-red-2 px-2 py-0.5 text-xs text-ink-red-4">{{ __('undone') }}</span>
              </a>
              <span class="hidden text-sm text-ink-gray-7 md:block">{{ size(x.size) }}</span>
              <span class="hidden text-sm text-ink-gray-7 md:block">{{ day(x.date) }}</span>
              <div class="flex items-center justify-end gap-1.5">
                <template v-if="badges[x.name]">
                  <Badge
                    :label="'Drive: ' + { Copied: __('Copied'), Pending: __('Pending'), Failed: __('Failed') }[badges[x.name].status]"
                    :theme="{ Copied: 'green', Pending: 'orange', Failed: 'red' }[badges[x.name].status]"
                    variant="subtle"
                  />
                  <Button
                    v-if="badges[x.name].status === 'Failed' && badges[x.name].error"
                    size="sm"
                    variant="ghost"
                    :label="__('Try again')"
                    :title="badges[x.name].error"
                    @click="$emit('retry', badges[x.name].copy)"
                  />
                </template>
                <a :href="fileUrl(x)" class="panda-icon-btn" :title="__('Download')"><LucideDownload class="h-5 w-5" /></a>
              </div>
            </div>
          </template>
        </div>
      </template>
    </div>
  </section>
</template>

<script setup>
import GoogleLogo from '@/components/Icons/GoogleLogo.vue'
import LucideFolder from '~icons/lucide/folder'
import LucideFolderOpen from '~icons/lucide/folder-open'
import LucideChevronsDownUp from '~icons/lucide/chevrons-down-up'
import LucideChevronsUpDown from '~icons/lucide/chevrons-up-down'
import { Badge, Button } from 'frappe-ui'
import { computed, reactive, ref, watch } from 'vue'

const props = defineProps({
  deal: { type: String, required: true },
  files: { type: Object, default: null },
  badges: { type: Object, default: () => ({}) },
  openingDrive: { type: String, default: null },
})
defineEmits(['open-drive', 'retry'])

const meses = ['Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho', 'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro']
const monthLabel = (k) => (k ? `${meses[+k.slice(5, 7) - 1]} ${k.slice(0, 4)}` : __('No date'))
const day = (d) => (d ? d.split('-').reverse().join('/') : '')
const size = (b) => (!b ? '' : b < 1024 * 1024 ? `${Math.max(1, Math.round(b / 1024))} KB` : `${(b / 1024 / 1024).toFixed(1).replace('.', ',')} MB`)

const search = ref('')
const months = computed(() => {
  const q = search.value.trim().toLowerCase()
  const all = props.files?.months || []
  if (!q) return all
  return all
    .map((m) => ({
      ...m,
      folders: m.folders
        .map((f) => ((f.supplier || '').toLowerCase().includes(q) ? f : { ...f, files: f.files.filter((x) => x.file_name.toLowerCase().includes(q)) }))
        .filter((f) => f.files.length),
    }))
    .filter((m) => m.folders.length)
})

// Meses: só o mais recente começa aberto. Parcelas: abertas (guarda-se as fechadas).
const state = reactive({})
let started = false
watch(
  () => props.files?.months,
  (ms) => {
    if (!started && ms?.length) {
      state[ms[0].key] = true
      started = true
    }
  },
  { immediate: true },
)
const isOpen = (k) => !!state[k] || !!search.value.trim()
const isClosed = (k) => state[k] === false
function toggle(k) {
  // chave de mês: aberto = true; chave de parcela: fechada = false
  const isMonth = (props.files?.months || []).some((m) => m.key === k)
  state[k] = isMonth ? !state[k] : state[k] === false
}
const allOpen = computed(() => months.value.length > 0 && months.value.every((m) => state[m.key]))
function toggleAll() {
  const v = !allOpen.value
  months.value.forEach((m) => (state[m.key] = v))
}

const fileUrl = (x) => `/api/method/crm.panda.files.download?file=${encodeURIComponent(x.name)}`
const zipUrl = (f, month) =>
  `/api/method/crm.panda.files.download_zip?deal=${encodeURIComponent(props.deal)}` +
  (f ? `&line=${encodeURIComponent(f.line)}&number=${f.number}` : '') +
  (month ? `&month=${month}` : '')
</script>
