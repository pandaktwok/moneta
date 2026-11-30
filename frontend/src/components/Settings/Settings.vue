<template>
  <Dialog
    v-model:open="showSettings"
    :size="'5xl'"
    :disableOutsideClickToClose="disableSettingModalOutsideClick"
    @close="activeSettingsPage = ''"
  >
    <template #body>
      <div class="flex h-[calc(100vh_/_var(--panda-zoom,1)_-_8rem)] bg-surface-gray-1">
        <div
          class="flex flex-col m-1 rounded-l-lg w-56 shrink-0 bg-surface-gray-1 overflow-y-auto"
        >
          <div class="h-7.5 px-2 py-[7px] my-[3px] text-xs-medium text-ink-gray-5">
            {{ __('Settings') }}
          </div>
          <nav class="space-y-[3px] px-1">
            <SidebarItem
              v-for="item in menu"
              :key="item.key"
              :label="item.label"
              :active="selected?.key == item.key"
              class="w-full"
              :class="selected?.key != item.key && 'hover:!bg-surface-gray-3'"
              @click="activeSettingsPage = item.key"
            >
              <template #prefix>
                <Icon :icon="item.icon" class="size-4 text-ink-gray-7" />
              </template>
            </SidebarItem>
          </nav>
        </div>
        <div
          class="flex flex-col flex-1 overflow-y-auto bg-surface-elevation-2"
        >
          <div v-if="activeTab?.parent" class="px-8 pt-6">
            <Button
              variant="ghost"
              iconLeft="arrow-left"
              :label="__('Back to connections')"
              @click="activeSettingsPage = activeTab.parent"
            />
          </div>
          <component :is="activeTab.component" v-if="activeTab" />
        </div>
      </div>
    </template>
  </Dialog>
</template>
<script setup>
// O PandaProject mostra só o que se configura no dia a dia: as conexões e o agente.
// Usuários e acessos são do Janus; o restante é ajustado no código.
import EmailConfig from '@/components/Settings/EmailConfig.vue'
import ConnectionsSettings from '@/components/Settings/ConnectionsSettings.vue'
import AgentSettings from '@/components/Settings/AgentSettings.vue'
import LucidePlug from '~icons/lucide/plug'
import LucideBot from '~icons/lucide/bot'
import Icon from '@/components/Icon.vue'
import { usersStore } from '@/stores/users'
import {
  showSettings,
  activeSettingsPage,
  disableSettingModalOutsideClick,
} from '@/composables/settings'
import { Button, Dialog, SidebarItem, toast } from 'frappe-ui'
import { markRaw, computed, ref, watch } from 'vue'

const { isAdmin } = usersStore()

// `parent`: página que não aparece no menu e é aberta de dentro de outra.
const pages = [
  {
    key: 'Connections',
    label: __('Connections'),
    icon: LucidePlug,
    component: markRaw(ConnectionsSettings),
  },
  {
    key: 'AI Agent',
    label: __('Agents'),
    icon: LucideBot,
    component: markRaw(AgentSettings),
  },
  {
    key: 'Accounts',
    label: __('Accounts'),
    component: markRaw(EmailConfig),
    parent: 'Connections',
  },
]

const allowed = computed(() => (isAdmin() ? pages : []))
const menu = computed(() => allowed.value.filter((page) => !page.parent))

const current = ref('Connections')
const activeTab = computed(
  () => allowed.value.find((p) => p.key === current.value) || menu.value[0],
)
// Item do menu destacado: a própria página ou a que a contém.
const selected = computed(() =>
  menu.value.find(
    (p) => p.key === (activeTab.value?.parent || activeTab.value?.key),
  ),
)

// Só o administrador configura: quem não é recebe o aviso no lugar da janela.
watch(showSettings, (open) => {
  if (!open || isAdmin()) return
  showSettings.value = false
  toast.info(__('Only an administrator can change settings.'))
})

// Quem pede uma página pode usar o nome interno ou o traduzido.
watch(
  activeSettingsPage,
  (name) => {
    const page = pages.find((p) =>
      [p.key, p.label, __(p.key)].includes(name),
    )
    current.value = page?.key || 'Connections'
  },
  { immediate: true },
)
</script>
