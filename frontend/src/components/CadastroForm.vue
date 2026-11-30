<template>
  <!-- Formulário do cadastro do fornecedor. Usado no painel do chat e na ficha em Contatos. -->
  <div class="flex flex-col gap-3">
    <label class="block">
      <span class="panda-label">{{ __('Name or company name') }}<i v-if="!v.nome" class="panda-missing">{{ __('missing') }}</i></span>
      <input v-model="form.nome" type="text" class="panda-input" />
    </label>
    <label class="block">
      <span class="panda-label">{{ __('Trade name') }}<i class="panda-optional">{{ __('optional') }}</i></span>
      <input v-model="form.fantasia" type="text" class="panda-input" />
    </label>
    <label class="block">
      <span class="panda-label">{{ __('CPF or CNPJ') }}<i v-if="!v.documento" class="panda-missing">{{ __('missing') }}</i></span>
      <input v-model="form.documento" type="text" inputmode="numeric" class="panda-input" />
    </label>
    <label class="block">
      <span class="panda-label">{{ __('Email') }}<i v-if="!v.email" class="panda-missing">{{ __('missing') }}</i></span>
      <input v-model="form.email" type="email" class="panda-input" />
    </label>
    <label class="block">
      <span class="panda-label">{{ __('Phone') }}<i v-if="!v.telefone" class="panda-missing">{{ __('missing') }}</i></span>
      <input v-model="form.telefone" type="tel" class="panda-input" />
    </label>

    <div>
      <span class="panda-label">{{ __('Gender') }}<i v-if="!v.genero" class="panda-missing">{{ __('missing') }}</i></span>
      <div class="panda-segment !h-auto w-full flex-wrap border border-outline-gray-2">
        <button v-for="g in ficha.genders" :key="g" type="button" class="flex-1" :class="form.genero === g && 'panda-segment-active'" @click="form.genero = g">{{ g }}</button>
      </div>
    </div>

    <label class="block">
      <span class="panda-label">{{ __('Address') }}<i v-if="!v.endereco" class="panda-missing">{{ __('missing') }}</i></span>
      <textarea v-model="form.endereco" rows="2" class="panda-input !h-auto py-2" />
    </label>

    <div>
      <span class="panda-label">{{ __('PIX key') }}<i v-if="!v.pix" class="panda-missing">{{ __('missing') }}</i></span>
      <select v-model="form.pix_tipo" class="panda-input">
        <option value="">{{ __('Choose the kind of key') }}</option>
        <option v-for="t in ficha.pix_types" :key="t.value" :value="t.value">{{ pixOption(t) }}</option>
      </select>
      <input v-if="form.pix_tipo === 'Outra'" v-model="form.pix" type="text" class="panda-input mt-2" :placeholder="__('Type the PIX key')" />
      <p v-else-if="form.pix_tipo" class="mt-1.5 text-sm" :class="pixValue ? 'text-ink-gray-7' : 'text-ink-amber-9'">
        {{ pixValue ? __('Key in use') + ': ' + pixValue : __('Fill in the field above that this key uses.') }}
      </p>
    </div>

    <div>
      <span class="panda-label">{{ __('Social networks') }}<i class="panda-optional">{{ __('optional') }}</i></span>
      <div class="flex flex-col gap-2">
        <label v-for="n in ficha.networks" :key="n.key" class="flex items-center gap-2">
          <span class="w-20 shrink-0 text-sm text-ink-gray-7">{{ n.key === 'outra' ? __('Other network') : n.label }}</span>
          <input v-model="form.redes[n.key]" type="text" class="panda-input" :placeholder="n.key === 'outra' ? __('Link or name') : '@' + __('user or link')" />
        </label>
      </div>
    </div>

    <button class="panda-btn-primary w-full justify-center" :disabled="busy || !dirty" @click="submit">
      <LucideSave class="h-5 w-5" />{{ __('Save registration') }}
    </button>
  </div>
</template>

<script setup>
import { computed, reactive, watch } from 'vue'

const props = defineProps({
  ficha: { type: Object, required: true },
  busy: { type: Boolean, default: false },
})
const emit = defineEmits(['save'])

const SIMPLES = ['nome', 'fantasia', 'documento', 'email', 'telefone', 'genero', 'endereco', 'pix_tipo']
const v = computed(() => props.ficha.values)
const form = reactive({ redes: {} })
function reset() {
  for (const k of SIMPLES) form[k] = v.value[k] || ''
  form.pix = v.value.pix_tipo === 'Outra' ? v.value.pix || '' : ''
  form.redes = { ...v.value.redes }
}
watch(() => props.ficha.values, reset, { immediate: true })

// CPF/CNPJ, telefone e e-mail servem de chave PIX: o valor acompanha o campo do próprio cadastro.
const pixSource = { Documento: 'documento', Telefone: 'telefone', 'E-mail': 'email' }
const pixValue = computed(() => form[pixSource[form.pix_tipo]] || '')
const pixOption = (t) => (pixSource[t.value] && form[pixSource[t.value]] ? `${t.label} (${form[pixSource[t.value]]})` : t.label)

function changes() {
  const d = {}
  for (const k of SIMPLES) if ((form[k] || '') !== (v.value[k] || '')) d[k] = form[k]
  if (form.pix_tipo === 'Outra' && form.pix !== (v.value.pix_tipo === 'Outra' ? v.value.pix || '' : '')) {
    d.pix_tipo = 'Outra'
    d.pix = form.pix
  }
  const redes = {}
  for (const k in form.redes) if ((form.redes[k] || '') !== (v.value.redes[k] || '')) redes[k] = form.redes[k]
  if (Object.keys(redes).length) d.redes = redes
  return d
}
const dirty = computed(() => Object.keys(changes()).length > 0)
const submit = () => emit('save', changes())
</script>
