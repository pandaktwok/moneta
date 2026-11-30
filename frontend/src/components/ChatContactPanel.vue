<template>
  <!-- Painel do contato à direita da conversa (modelo do Chatwoot, MIT):
       cartão do contato/fornecedor e "ferramentas" em seções que abrem e fecham. -->
  <aside class="relative flex min-h-0 flex-col overflow-y-auto border-l border-outline-gray-1 bg-surface-base">
    <div v-if="!card" class="p-6 text-center text-base text-ink-gray-5">{{ __('Loading...') }}</div>

    <template v-else>
      <!-- Cartão -->
      <div class="flex flex-col items-center gap-2 border-b border-outline-gray-1 px-4 py-5 text-center">
        <button class="panda-icon-btn absolute right-2 top-2 lg:hidden" :title="__('Close')" @click="$emit('close')"><LucideX class="h-5 w-5" /></button>
        <img v-if="card.image" :src="card.image" class="h-20 w-20 rounded-full object-cover" />
        <div v-else class="grid h-20 w-20 place-items-center rounded-full bg-[var(--panda-primary-soft)] text-3xl font-semibold text-[var(--panda-primary)]">
          {{ (card.full_name || card.title || '?').trim().charAt(0).toUpperCase() }}
        </div>
        <div class="text-xl-semibold text-ink-gray-9">{{ card.full_name || card.title }}</div>
        <div v-if="card.number" class="flex items-center gap-1.5 text-base text-ink-gray-7"><LucidePhone class="h-4 w-4" />{{ card.number }}</div>
        <div class="flex flex-wrap justify-center gap-1.5">
          <span v-if="card.is_supplier" class="rounded-full bg-surface-green-2 px-3 py-1 text-sm-semibold text-ink-green-9">{{ __('Supplier') }}</span>
          <span v-for="o in (card.origins || []).filter((x) => x !== 'Fornecedor')" :key="o" class="rounded-full bg-surface-gray-2 px-3 py-1 text-sm text-ink-gray-7">{{ o }}</span>
          <span v-if="!card.contact" class="rounded-full bg-surface-amber-2 px-3 py-1 text-sm-semibold text-ink-amber-9">{{ __('Not in contacts yet') }}</span>
        </div>
      </div>

      <!-- Adicionar ao fornecedor -->
      <section class="panda-acc">
        <button class="panda-acc-head" @click="toggle('link')">
          <LucideUserPlus class="h-5 w-5 text-[var(--panda-primary)]" />
          <span class="flex-1 text-left">{{ card.contact ? __('Linked supplier') : __('Add to supplier') }}</span>
          <LucideChevronDown class="h-5 w-5 transition-transform" :class="open.link && 'rotate-180'" />
        </button>
        <div v-if="open.link" class="panda-acc-body">
          <template v-if="card.contact && !picking">
            <p class="text-sm text-ink-gray-7">{{ __('This conversation is linked to') }} <b>{{ card.full_name }}</b>.</p>
            <button v-if="!card.is_supplier" class="panda-btn-primary w-full justify-center" :disabled="busy" @click="link(card.contact)">
              <LucideBadgeCheck class="h-5 w-5" />{{ __('Mark as supplier') }}
            </button>
            <div class="flex gap-2">
              <button class="panda-tool flex-1 justify-center border border-outline-gray-2" @click="startPicking">{{ __('Change supplier') }}</button>
              <button class="panda-tool flex-1 justify-center border border-outline-gray-2" :disabled="busy" @click="unlink">{{ __('Unlink') }}</button>
            </div>
          </template>
          <template v-else>
            <p class="text-sm text-ink-gray-7">{{ __('Choose the supplier this number belongs to.') }}</p>
            <label class="panda-search !h-11">
              <LucideSearch class="h-4 w-4 shrink-0 text-ink-gray-6" />
              <input v-model="q" type="text" :placeholder="__('Search by name, number or email')" @input="search" />
            </label>
            <div class="max-h-64 overflow-y-auto rounded-xl border border-outline-gray-1">
              <div v-if="!results.length" class="p-3 text-center text-sm text-ink-gray-5">{{ searching ? __('Loading...') : __('No contacts found') }}</div>
              <button v-for="r in results" :key="r.name" class="flex w-full items-center gap-3 border-b border-outline-gray-1 px-3 py-2.5 text-left last:border-0 hover:bg-surface-gray-2" :disabled="busy" @click="link(r.name)">
                <img v-if="r.image" :src="r.image" class="h-9 w-9 shrink-0 rounded-full object-cover" />
                <div v-else class="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-surface-gray-3 text-base-semibold text-ink-gray-7">{{ (r.full_name || '?').charAt(0).toUpperCase() }}</div>
                <span class="min-w-0 flex-1">
                  <span class="block truncate text-base-medium text-ink-gray-9">{{ r.full_name }}</span>
                  <span class="block truncate text-sm text-ink-gray-6">{{ r.phone_br || r.email || '—' }}</span>
                </span>
              </button>
            </div>
            <button class="panda-tool w-full justify-center border border-outline-gray-2" :disabled="busy" @click="link(null)">
              <LucidePlus class="h-5 w-5" />{{ __('Create new supplier from this conversation') }}
            </button>
            <button v-if="picking" class="text-sm text-ink-gray-6 underline" @click="picking = false">{{ __('Cancel') }}</button>
          </template>
        </div>
      </section>

      <template v-if="card.contact">
        <!-- Encontrado na conversa -->
        <section v-if="card.suggestions.length" class="panda-acc !bg-surface-green-1">
          <div class="panda-acc-head cursor-default"><LucideSparkles class="h-5 w-5 text-ink-green-9" /><span class="flex-1 text-left">{{ __('Found in the conversation') }}</span></div>
          <div class="panda-acc-body">
            <div v-for="s in card.suggestions" :key="s.key" class="flex items-center gap-2">
              <span class="min-w-0 flex-1">
                <span class="block text-sm text-ink-gray-6">{{ s.label }}</span>
                <span class="block truncate text-base-medium text-ink-gray-9">{{ s.value }}</span>
              </span>
              <button class="panda-tool border border-outline-gray-2 bg-surface-base" :disabled="busy" @click="save(s.data)"><LucideCheck class="h-5 w-5" />{{ __('Save') }}</button>
            </div>
          </div>
        </section>

        <!-- Preencher cadastro -->
        <section class="panda-acc">
          <button class="panda-acc-head" @click="toggle('ask')">
            <LucideClipboardList class="h-5 w-5 text-[var(--panda-primary)]" />
            <span class="flex-1 text-left">{{ __('Complete registration') }}</span>
            <span v-if="card.missing_required" class="panda-count !bg-surface-amber-2 !text-ink-amber-9">{{ card.missing_required }}</span>
            <LucideChevronDown class="h-5 w-5 transition-transform" :class="open.ask && 'rotate-180'" />
          </button>
          <div v-if="open.ask" class="panda-acc-body">
            <p v-if="!card.missing.length" class="flex items-center gap-2 text-base text-ink-green-9"><LucideCircleCheck class="h-5 w-5" />{{ __('Registration complete.') }}</p>
            <template v-else>
              <p v-if="!card.missing_required" class="flex items-center gap-2 text-base text-ink-green-9"><LucideCircleCheck class="h-5 w-5" />{{ __('Required data complete.') }}</p>
              <p class="text-sm text-ink-gray-7">{{ __('Missing from the registration. Check what you want to ask for:') }}</p>
              <label v-for="m in card.missing" :key="m.key" class="flex cursor-pointer items-center gap-3 rounded-lg px-1 py-1.5 text-base text-ink-gray-9 hover:bg-surface-gray-2">
                <input v-model="asking" type="checkbox" class="panda-check" :value="m.key" />
                <span class="flex-1">{{ m.label }}</span>
                <i v-if="!m.required" class="panda-optional">{{ __('optional') }}</i>
              </label>
              <label class="block">
                <span class="mb-1 block text-sm text-ink-gray-6">{{ __('Sign the message as') }}</span>
                <input v-model="org" type="text" class="panda-input" />
              </label>
              <div v-if="asking.length" class="whitespace-pre-wrap rounded-xl bg-surface-gray-2 p-3 text-sm text-ink-gray-8">{{ preview }}</div>
              <button class="panda-btn-primary w-full justify-center" :disabled="busy || !asking.length" @click="ask">
                <LucideSend class="h-5 w-5" />{{ card.channel === 'WhatsApp' ? __('Send request on WhatsApp') : __('Send request') }}
              </button>
            </template>
          </div>
        </section>

        <!-- Dados do cadastro -->
        <section class="panda-acc">
          <button class="panda-acc-head" @click="toggle('data')">
            <LucideIdCard class="h-5 w-5 text-[var(--panda-primary)]" />
            <span class="flex-1 text-left">{{ __('Registration data') }}</span>
            <LucideChevronDown class="h-5 w-5 transition-transform" :class="open.data && 'rotate-180'" />
          </button>
          <div v-if="open.data" class="panda-acc-body">
            <CadastroForm :ficha="card" :busy="busy" @save="save" />
          </div>
        </section>
      </template>

      <!-- Projeto -->
      <section class="panda-acc">
        <button class="panda-acc-head" @click="toggle('deal')">
          <LucideFolderKanban class="h-5 w-5 text-[var(--panda-primary)]" />
          <span class="flex-1 text-left">{{ __('Project') }}</span>
          <LucideChevronDown class="h-5 w-5 transition-transform" :class="open.deal && 'rotate-180'" />
        </button>
        <div v-if="open.deal" class="panda-acc-body">
          <router-link v-if="card.deal" :to="{ name: 'Deal', params: { dealId: card.deal } }" class="text-base-medium text-[var(--panda-primary)] hover:underline">{{ card.deal_name || card.deal }}</router-link>
          <p v-else class="text-sm text-ink-gray-6">{{ __('No project linked') }}</p>
          <button class="panda-tool w-full justify-center border border-outline-gray-2" @click="$emit('link-deal')">{{ __('Link to project') }}</button>
        </div>
      </section>
    </template>
  </aside>
</template>

<script setup>
import { call, toast } from 'frappe-ui'
import CadastroForm from '@/components/CadastroForm.vue'
import { computed, reactive, ref, watch } from 'vue'

const props = defineProps({
  conversation: { type: String, required: true },
  // muda quando chega mensagem nova: recarrega o cartão (sugestões lidas da conversa)
  tick: { type: Number, default: 0 },
})
const emit = defineEmits(['changed', 'close', 'link-deal'])

const card = ref(null)
const busy = ref(false)
const open = reactive({ link: true, ask: true, data: false, deal: false })
const toggle = (k) => (open[k] = !open[k])
const msg = (e) => e?.messages?.[0] || e?.message || String(e)

// ---- cadastro
const asking = ref([])
const org = ref('')
function apply(c) {
  card.value = c
  const faltam = (c.missing || []).map((m) => m.key)
  asking.value = asking.value.filter((k) => faltam.includes(k))
  if (!org.value) org.value = c.org || ''
  picking.value = false
}
async function load() {
  try {
    apply(await call('crm.panda.cadastro.get_card', { conversation: props.conversation }))
  } catch (e) {
    toast.error(msg(e))
  }
}
async function run(method, args, okText) {
  busy.value = true
  try {
    const r = await call(method, { conversation: props.conversation, ...args })
    if (r?.conversation) apply(r)
    if (okText) toast.success(okText)
    emit('changed')
    return r
  } catch (e) {
    toast.error(msg(e))
  } finally {
    busy.value = false
  }
}
const save = (data) => run('crm.panda.cadastro.save_card', { data }, __('Saved'))

// ---- pedido de cadastro (o texto é o mesmo que o servidor monta)
const pedido = {
  nome: 'Nome completo ou razão social',
  fantasia: 'Nome fantasia (se tiver)',
  documento: 'CPF ou CNPJ',
  email: 'E-mail',
  telefone: 'Telefone para contato',
  genero: 'É empresa ou pessoa física? (empresa, masculino ou feminino)',
  endereco: 'Endereço completo (rua, número, bairro, cidade e CEP)',
  pix: 'Chave PIX (se for o CPF/CNPJ ou o celular, é só dizer)',
  redes: 'Redes sociais, se tiver (Instagram, Facebook, X, YouTube, Spotify ou outra)',
}
const preview = computed(() => {
  const itens = (card.value?.missing || []).filter((m) => asking.value.includes(m.key)).map((m, i) => `${i + 1}. ${pedido[m.key]}`)
  return `Olá! Aqui é da ${org.value || card.value?.org}.\nEstamos atualizando o seu cadastro de fornecedor/colaborador. Poderia nos enviar, por favor, os dados abaixo?\n\n${itens.join('\n')}\n\nPode responder por aqui mesmo, um item por linha. Obrigado!`
})
async function ask() {
  const r = await run('crm.panda.cadastro.request_data', { fields: asking.value, org: org.value }, __('Request sent'))
  if (r) asking.value = []
}

// ---- vínculo com fornecedor
const picking = ref(false)
const q = ref('')
const results = ref([])
const searching = ref(false)
let timer
function search() {
  clearTimeout(timer)
  searching.value = true
  timer = setTimeout(async () => {
    try {
      results.value = await call('crm.panda.contatos.buscar', { q: q.value })
    } catch (e) {
      results.value = []
    } finally {
      searching.value = false
    }
  }, 250)
}
function startPicking() {
  picking.value = true
  search()
}
const link = (contact) => run('crm.panda.cadastro.link_supplier', { contact }, __('Supplier linked'))
const unlink = () => run('crm.panda.cadastro.unlink', {})

watch(
  () => props.conversation,
  () => {
    card.value = null
    q.value = ''
    asking.value = []
    load().then(() => !card.value?.contact && search())
  },
  { immediate: true },
)
watch(() => props.tick, load)
</script>
