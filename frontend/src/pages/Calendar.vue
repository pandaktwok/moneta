<template>
  <!-- Calendário no estilo do Mailflare (AGPL-3.0, github.com/hieunc229/mailflare):
       painel "próximos" à esquerda e grade de semana / dia / mês à direita.
       Os dados continuam vindo de crm.panda.calendario (Google + programa + tarefas + pagamentos). -->
  <LayoutHeader>
    <template #left-header>
      <Breadcrumbs :items="[{ label: __('Calendar'), route: { name: 'Calendar' } }]" />
    </template>
    <template #right-header>
      <Button v-if="state?.calendars?.some((c) => c.authorized)" variant="ghost" :loading="syncing" :label="__('Sync now')" @click="syncNow">
        <template #prefix><LucideRefreshCw class="h-4 w-4" /></template>
      </Button>
    </template>
  </LayoutHeader>

  <div class="panda-canvas flex min-h-0 flex-1 flex-col gap-3 p-3">
    <!-- Conexão com o Google -->
    <div v-if="state && !state.calendars.length" class="panda-card flex flex-wrap items-center gap-3 p-3 text-base text-ink-gray-8">
      <LucideCalendarSync class="h-5 w-5 text-[var(--panda-accent)]" />
      <span class="min-w-0 flex-1">
        {{ state.google_enabled ? __('Connect your Google Calendar to see and create events here.') : __('Google is not configured yet. Ask an administrator to paste the Google key in Connections.') }}
      </span>
      <button v-if="state.google_enabled" class="panda-btn-primary" :disabled="connecting" @click="connect">{{ __('Connect Google Calendar') }}</button>
    </div>
    <div v-else-if="pending.length" class="flex flex-wrap items-center gap-3 rounded-2xl border border-outline-amber-2 bg-surface-amber-1 p-3 text-base">
      <span class="min-w-0 flex-1">{{ __('A calendar connection is not authorized yet.') }}</span>
      <Button size="md" :label="__('Authorize')" @click="authorize(pending[0].name)" />
    </div>

    <!-- Barra: título, navegação, visão, novo -->
    <div class="flex flex-wrap items-center gap-2">
      <h1 class="min-w-48 text-2xl-semibold capitalize text-ink-gray-9">{{ title }}</h1>
      <button class="panda-round" :title="__('Previous')" @click="go(-1)"><LucideChevronLeft class="h-6 w-6" /></button>
      <button class="panda-round" :title="__('Next')" @click="go(1)"><LucideChevronRight class="h-6 w-6" /></button>
      <button class="panda-pill" @click="today">{{ __('Today') }}</button>
      <div class="panda-segment">
        <button v-for="v in views" :key="v.key" :class="view === v.key && 'panda-segment-active'" @click="view = v.key">{{ v.label }}</button>
      </div>
      <div class="ml-auto hidden flex-wrap items-center gap-3 text-sm text-ink-gray-7 xl:flex">
        <span v-for="k in kinds" :key="k.key" class="flex items-center gap-1.5"><i class="h-3 w-3 rounded-full" :style="{ background: k.color }" />{{ k.label }}</span>
      </div>
      <button class="panda-btn-primary ml-auto xl:ml-0" @click="openNew(selected)"><LucidePlus class="h-5 w-5" />{{ __('New event') }}</button>
    </div>

    <div class="flex min-h-0 flex-1 flex-col gap-3 lg:flex-row">
      <!-- Painel: dia selecionado + próximos -->
      <aside class="panda-card order-2 flex shrink-0 flex-col overflow-y-auto p-4 lg:order-1 lg:w-72">
        <template v-for="g in agenda" :key="g.key">
          <div class="mb-2 mt-4 flex items-center gap-2 first:mt-0">
            <h3 class="text-lg-semibold text-ink-gray-9">{{ g.label }}</h3>
            <span v-if="g.sub" class="text-sm text-ink-gray-6">{{ g.sub }}</span>
          </div>
          <div v-if="data?.days?.[g.key]" class="mb-2 rounded-lg p-2 text-sm" :class="data.days[g.key] === 'red' ? 'bg-surface-red-2 text-ink-red-4' : 'bg-surface-amber-1 text-ink-amber-3'">
            {{ data.days[g.key] === 'red' ? __('Conflict: different events at the same time.') : __('Attention: same event name with different times.') }}
          </div>
          <div v-if="!g.items.length" class="text-base text-ink-gray-5">{{ __('Nothing scheduled') }}</div>
          <div v-for="it in g.items" :key="it.kind + it.id" class="group flex items-start gap-3 rounded-lg px-1 py-2 hover:bg-surface-gray-2">
            <i class="mt-1 h-4 w-4 shrink-0 rounded-full border-2 border-white shadow" :style="{ background: colorOf(it) }" />
            <div class="min-w-0 flex-1">
              <div class="flex items-center gap-1 text-base text-ink-gray-9">
                <span class="min-w-0 break-words">{{ it.title }}</span>
                <LucideTriangleAlert v-if="it.conflict" class="h-4 w-4 shrink-0" :class="it.conflict === 'time' ? 'text-ink-red-4' : 'text-ink-amber-3'" />
              </div>
              <div class="mt-0.5 text-sm text-ink-gray-6">{{ range(it) }} · {{ it.origins.join(', ') }}</div>
              <router-link v-if="it.deal" :to="{ name: 'Deal', params: { dealId: it.deal } }" class="text-sm font-medium text-[var(--panda-accent)] hover:underline">{{ __('Open project') }}</router-link>
            </div>
            <button v-if="it.kind === 'event'" class="panda-icon-btn opacity-60 group-hover:opacity-100" :title="__('Delete')" @click="removeEvent(it)">
              <LucideTrash2 class="h-5 w-5" />
            </button>
          </div>
        </template>
        <MonetaMarca v-if="agenda.every((g) => !g.items.length)" class="mx-auto mt-auto h-32 pt-6" />
      </aside>

      <!-- Grade -->
      <section class="panda-card order-1 flex min-h-[28rem] min-w-0 flex-1 flex-col overflow-hidden lg:order-2 lg:min-h-0">
        <!-- Mês -->
        <template v-if="view === 'month'">
          <div class="grid grid-cols-7 border-b border-outline-gray-1 text-center text-sm-medium text-ink-gray-7">
            <div v-for="w in weekdays" :key="w" class="py-2">{{ w }}</div>
          </div>
          <div class="grid min-h-0 flex-1 auto-rows-fr grid-cols-7 overflow-y-auto">
            <div
              v-for="c in cells"
              :key="c.key"
              class="min-h-[6rem] cursor-pointer border-b border-r border-outline-gray-1 p-1.5 hover:bg-surface-gray-1"
              :class="[c.other ? 'bg-surface-gray-1 opacity-60' : '', dayClass(c.key), selected === c.key ? 'ring-2 ring-inset ring-[var(--panda-primary)]' : '']"
              @click="selected = c.key"
              @dblclick="openNew(c.key)"
            >
              <div class="mb-1 flex items-center justify-between">
                <span class="grid h-7 min-w-7 place-items-center rounded-full px-1 text-base" :class="c.key === todayKey ? 'bg-[var(--panda-primary)] font-semibold text-white' : 'text-ink-gray-8'">{{ c.day }}</span>
                <LucideTriangleAlert v-if="data?.days?.[c.key]" class="h-4 w-4" :class="data.days[c.key] === 'red' ? 'text-ink-red-4' : 'text-ink-amber-3'" />
              </div>
              <div v-for="it in itemsOf(c.key).slice(0, 3)" :key="it.kind + it.id" class="panda-event-chip" :style="chipStyle(it)" :title="it.title">
                {{ it.all_day ? '' : hora(it.start) + ' ' }}{{ it.title }}
              </div>
              <div v-if="itemsOf(c.key).length > 3" class="px-1 text-xs-medium text-ink-gray-6">+{{ itemsOf(c.key).length - 3 }} {{ __('more') }}</div>
            </div>
          </div>
        </template>

        <!-- Semana / dia -->
        <template v-else>
          <div class="grid border-b border-outline-gray-1" :style="gridCols">
            <div />
            <div
              v-for="d in days"
              :key="d.key"
              class="cursor-pointer border-l border-outline-gray-1 px-2 py-2"
              :class="selected === d.key && 'bg-[var(--panda-primary-soft)]'"
              @click="selected = d.key"
            >
              <div class="text-sm" :class="d.key === todayKey ? 'font-semibold text-[var(--panda-accent)]' : 'text-ink-gray-7'">{{ d.weekday }}</div>
              <div class="text-3xl leading-tight" :class="d.key === todayKey ? 'font-semibold text-[var(--panda-accent)]' : 'text-ink-gray-9'">{{ d.day }}</div>
              <div v-for="it in allDayOf(d.key)" :key="it.kind + it.id" class="panda-event-chip mt-1" :style="chipStyle(it)" :title="it.title">{{ it.title }}</div>
            </div>
          </div>
          <div ref="scroller" class="min-h-0 flex-1 overflow-y-auto">
            <div class="relative grid" :style="[gridCols, { height: 24 * HOUR + 'px' }]">
              <div class="relative">
                <div v-for="h in 23" :key="h" class="absolute right-2 -translate-y-1/2 text-sm text-ink-gray-6" :style="{ top: h * HOUR + 'px' }">{{ pad(h) }}:00</div>
              </div>
              <div v-for="d in days" :key="d.key" class="relative border-l border-outline-gray-1" @click="clickSlot($event, d.key)">
                <div v-for="h in 23" :key="h" class="absolute inset-x-0 border-t border-outline-gray-1" :style="{ top: h * HOUR + 'px' }" />
                <div
                  v-for="b in blocksOf(d.key)"
                  :key="b.it.kind + b.it.id"
                  class="panda-event-block"
                  :style="{ top: b.top + 'px', height: b.height + 'px', left: `calc(${b.left}% + 2px)`, width: `calc(${b.width}% - 4px)`, background: colorOf(b.it) }"
                  :title="b.it.title + ' · ' + range(b.it)"
                  @click.stop="selected = d.key"
                >
                  <div class="truncate font-semibold">{{ b.it.title }}</div>
                  <div v-if="b.height > 34" class="truncate opacity-90">{{ range(b.it) }}</div>
                </div>
                <div v-if="d.key === todayKey" class="pointer-events-none absolute inset-x-0 z-10 flex items-center" :style="{ top: nowTop + 'px' }">
                  <i class="-ml-1.5 h-3 w-3 rounded-full bg-[var(--panda-primary)]" /><span class="h-0.5 flex-1 bg-[var(--panda-primary)]" />
                </div>
              </div>
            </div>
          </div>
        </template>
      </section>
    </div>
  </div>

  <!-- Novo compromisso -->
  <Dialog v-model:open="newDialog" :size="'lg'">
    <template #body>
      <div class="bg-surface-elevation-1 px-4 pb-4 pt-5 sm:px-6">
        <h3 class="mb-4 text-2xl-semibold text-ink-gray-9">{{ __('New event') }}</h3>
        <div class="flex flex-col gap-3">
          <FormControl v-model="form.title" :label="__('Title')" type="text" size="md" />
          <FormControl v-model="form.all_day" type="checkbox" :label="__('All day')" />
          <div class="grid grid-cols-2 gap-3">
            <div>
              <div class="mb-1.5 text-xs text-ink-gray-5">{{ __('Date') }}</div>
              <DatePicker :value="form.date" :format="dateFormat" @change="(v) => (form.date = v)" />
            </div>
            <div v-if="!form.all_day" class="grid grid-cols-2 gap-2">
              <FormControl v-model="form.start" :label="__('Start')" type="time" />
              <FormControl v-model="form.end" :label="__('End')" type="time" />
            </div>
          </div>
          <FormControl v-model="form.calendar" :label="__('Calendar')" type="select" :options="calendarOptions" />
          <FormControl v-if="form.calendar" v-model="form.meet" type="checkbox" :label="__('Add Google Meet link')" />
          <FormControl v-model="form.description" :label="__('Description')" type="textarea" :rows="2" />
        </div>
        <ErrorMessage v-if="error" class="mt-3" :message="error" />
      </div>
      <div class="flex flex-row-reverse gap-2 px-4 pb-6 pt-3 sm:px-6">
        <Button variant="solid" size="md" :label="__('Save')" :loading="busy" @click="saveEvent" />
        <Button size="md" :label="__('Cancel')" @click="newDialog = false" />
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import MonetaMarca from '@/components/MonetaMarca.vue'
import LayoutHeader from '@/components/LayoutHeader.vue'
import { getFormat } from '@/utils'
import { irParaFora } from '@/composables/janela'
import { Breadcrumbs, Button, call, DatePicker, Dialog, ErrorMessage, FormControl, toast } from 'frappe-ui'
import { useStorage } from '@vueuse/core'
import { computed, nextTick, onMounted, onUnmounted, reactive, ref, watch } from 'vue'

const HOUR = 56 // altura de uma hora na grade, em px
const pad = (n) => String(n).padStart(2, '0')
const key = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
const parse = (k) => new Date(+k.slice(0, 4), +k.slice(5, 7) - 1, +k.slice(8, 10))
const addDays = (d, n) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n)
const dateFormat = getFormat('', '', true, false, false)
const weekdays = ['Dom', 'Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb']
const meses = ['Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho', 'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro']
const views = [
  { key: 'day', label: __('Day') },
  { key: 'week', label: __('Week') },
  { key: 'month', label: __('Month') },
]
const kinds = [
  { key: 'event', label: __('Events'), color: '#86641F' },
  { key: 'task', label: __('Tasks'), color: '#7c3aed' },
  { key: 'payment', label: __('Payments'), color: '#ea580c' },
  { key: 'end', label: __('Project end'), color: '#dc2626' },
]
const colorOf = (it) => kinds.find((k) => k.key === it.kind)?.color || '#86641F'
const chipStyle = (it) => ({ background: colorOf(it) + '22', color: colorOf(it), borderLeft: `3px solid ${colorOf(it)}` })

const now = ref(new Date())
const todayKey = key(now.value)
const view = useStorage('pandaCalendarView', window.innerWidth < 640 ? 'day' : 'week')
const selected = ref(todayKey) // o dia selecionado também é a âncora da navegação
const data = ref(null)
const upcoming = ref([])
const state = ref(null)
const busy = ref(false)
const syncing = ref(false)
const connecting = ref(false)
const error = ref('')
const scroller = ref(null)

// ---- intervalo visível
const cells = computed(() => {
  const a = parse(selected.value)
  const first = new Date(a.getFullYear(), a.getMonth(), 1)
  const start = addDays(first, -first.getDay())
  return Array.from({ length: 42 }, (_, i) => {
    const d = addDays(start, i)
    return { key: key(d), day: d.getDate(), other: d.getMonth() !== first.getMonth() }
  })
})
const days = computed(() => {
  const a = parse(selected.value)
  const start = view.value === 'day' ? a : addDays(a, -a.getDay())
  return Array.from({ length: view.value === 'day' ? 1 : 7 }, (_, i) => {
    const d = addDays(start, i)
    return { key: key(d), day: d.getDate(), weekday: weekdays[d.getDay()] }
  })
})
const gridCols = computed(() => ({ gridTemplateColumns: `4rem repeat(${days.value.length}, minmax(0, 1fr))` }))
const span = computed(() => (view.value === 'month' ? [cells.value[0].key, cells.value[41].key] : [days.value[0].key, days.value[days.value.length - 1].key]))
const title = computed(() => {
  const a = parse(selected.value)
  return view.value === 'day' ? `${a.getDate()} de ${meses[a.getMonth()]} ${a.getFullYear()}` : `${meses[a.getMonth()]} ${a.getFullYear()}`
})
const pending = computed(() => (state.value?.calendars || []).filter((c) => !c.authorized))

// ---- itens
const group = (items) => {
  const m = {}
  for (const it of items || []) (m[it.start.slice(0, 10)] ||= []).push(it)
  return m
}
const byDay = computed(() => group(data.value?.items))
const itemsOf = (k) => byDay.value[k] || []
const allDayOf = (k) => itemsOf(k).filter((it) => it.all_day)
const hora = (s) => (s || '').slice(11, 16)
const range = (it) => (it.all_day ? __('All day') : hora(it.start) + (it.end && it.end !== it.start ? ' – ' + hora(it.end) : ''))
const dayClass = (k) => (data.value?.days?.[k] === 'red' ? '!bg-surface-red-1' : data.value?.days?.[k] === 'yellow' ? '!bg-surface-amber-1' : '')
const minutes = (s) => +s.slice(11, 13) * 60 + +s.slice(14, 16)

// Blocos da grade: eventos que se sobrepõem dividem a largura da coluna.
function blocksOf(k) {
  const list = itemsOf(k)
    .filter((it) => !it.all_day)
    .map((it) => {
      const a = minutes(it.start)
      const b = it.end && it.end.slice(0, 10) === k ? minutes(it.end) : it.end ? 24 * 60 : a
      return { it, a, b: Math.max(b, a + 30) }
    })
    .sort((x, y) => x.a - y.a || y.b - x.b)
  const out = []
  let cluster = []
  let end = -1
  const flush = () => {
    const cols = []
    for (const e of cluster) {
      let c = cols.findIndex((last) => last <= e.a)
      if (c < 0) c = cols.length
      cols[c] = e.b
      e.col = c
    }
    for (const e of cluster) {
      out.push({ it: e.it, top: (e.a / 60) * HOUR, height: Math.max(((e.b - e.a) / 60) * HOUR - 2, 24), left: (e.col * 100) / cols.length, width: 100 / cols.length })
    }
    cluster = []
  }
  for (const e of list) {
    if (cluster.length && e.a >= end) flush()
    cluster.push(e)
    end = Math.max(end, e.b)
  }
  if (cluster.length) flush()
  return out
}
const nowTop = computed(() => ((now.value.getHours() * 60 + now.value.getMinutes()) / 60) * HOUR)

// Painel da esquerda: dia selecionado (se não for hoje) + próximos 14 dias com algo marcado.
const dia = (k) => k.split('-').reverse().join('/')
const agenda = computed(() => {
  const up = group(upcoming.value)
  const amanha = key(addDays(now.value, 1))
  const out = []
  if (selected.value !== todayKey && selected.value !== amanha) {
    out.push({ key: selected.value, label: dia(selected.value), sub: weekdays[parse(selected.value).getDay()], items: itemsOf(selected.value) })
  }
  out.push({ key: todayKey, label: __('Today'), sub: dia(todayKey), items: up[todayKey] || [] })
  out.push({ key: amanha, label: __('Tomorrow'), sub: dia(amanha), items: up[amanha] || [] })
  for (const k of Object.keys(up).sort()) {
    if (k > amanha && k !== selected.value) out.push({ key: k, label: dia(k), sub: weekdays[parse(k).getDay()], items: up[k] })
  }
  return out
})

async function load() {
  const [a, b] = span.value
  data.value = await call('crm.panda.calendario.get_events', { start: a, end: b })
}
async function loadUpcoming() {
  const r = await call('crm.panda.calendario.get_events', { start: todayKey, end: key(addDays(now.value, 14)) })
  upcoming.value = r.items
}
const reload = () => Promise.all([load(), loadUpcoming()])
async function loadState() {
  state.value = await call('crm.panda.calendario.get_state')
}
function go(n) {
  const a = parse(selected.value)
  selected.value = key(view.value === 'month' ? new Date(a.getFullYear(), a.getMonth() + n, 1) : addDays(a, n * (view.value === 'week' ? 7 : 1)))
}
const today = () => (selected.value = todayKey)
watch(() => span.value.join(), load)
const scrollToMorning = () => nextTick(() => scroller.value && (scroller.value.scrollTop = 7 * HOUR - 8))
watch(view, scrollToMorning)

const msg = (e) => e?.messages?.[0] || e?.message || String(e)
async function connect() {
  connecting.value = true
  try {
    await irParaFora(async () => (await call('crm.panda.calendario.connect', { calendar_name: 'Google' })).url)
  } catch (e) {
    toast.error(msg(e))
  } finally {
    connecting.value = false
  }
}
async function authorize(name) {
  try {
    await irParaFora(async () => (await call('crm.panda.calendario.reauthorize', { name })).url)
  } catch (e) {
    toast.error(msg(e))
  }
}
async function syncNow() {
  syncing.value = true
  try {
    await call('crm.panda.calendario.sync_now')
    await reload()
    toast.success(__('Synced'))
  } catch (e) {
    toast.error(msg(e))
  } finally {
    syncing.value = false
  }
}

// ---- novo compromisso
const newDialog = ref(false)
const form = reactive({ title: '', date: '', all_day: false, start: '09:00', end: '10:00', calendar: '', meet: false, description: '' })
const calendarOptions = computed(() => [
  { label: __('Only in the program'), value: '' },
  ...(state.value?.calendars || []).filter((c) => c.authorized).map((c) => ({ label: `Google — ${c.calendar_name}`, value: c.name })),
])
function openNew(k, start = '09:00', end = '10:00') {
  Object.assign(form, { title: '', date: k || todayKey, all_day: false, start, end, calendar: '', meet: false, description: '' })
  error.value = ''
  newDialog.value = true
}
// Clique num horário vazio da grade: abre o compromisso já naquela hora (de meia em meia hora).
function clickSlot(ev, k) {
  const y = ev.clientY - ev.currentTarget.getBoundingClientRect().top
  const m = Math.min(Math.max(Math.floor(((y / ev.currentTarget.offsetHeight) * 24 * 60) / 30) * 30, 0), 23 * 60)
  selected.value = k
  openNew(k, `${pad(Math.floor(m / 60))}:${pad(m % 60)}`, `${pad(Math.floor((m + 60) / 60) % 24)}:${pad(m % 60)}`)
}
async function saveEvent() {
  busy.value = true
  error.value = ''
  try {
    const ini = form.all_day ? `${form.date} 00:00:00` : `${form.date} ${form.start}:00`
    const fim = form.all_day ? `${form.date} 23:59:59` : `${form.date} ${form.end}:00`
    await call('crm.panda.calendario.create_event', {
      title: form.title,
      starts_on: ini,
      ends_on: fim,
      all_day: form.all_day ? 1 : 0,
      calendar: form.calendar || null,
      meet: form.meet ? 1 : 0,
      description: form.description,
    })
    newDialog.value = false
    await reload()
  } catch (e) {
    error.value = msg(e)
  } finally {
    busy.value = false
  }
}
async function removeEvent(it) {
  if (!window.confirm(`${__('Delete')} "${it.title}"?`)) return
  try {
    await call('crm.panda.calendario.delete_event', { name: it.id })
    await reload()
  } catch (e) {
    toast.error(msg(e))
  }
}

let timer
onMounted(async () => {
  timer = setInterval(() => (now.value = new Date()), 60000)
  await Promise.all([reload(), loadState()])
  scrollToMorning()
})
onUnmounted(() => clearInterval(timer))
</script>
