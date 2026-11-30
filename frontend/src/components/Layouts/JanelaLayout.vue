<!-- A Moneta dentro do Janus: o cabeçalho e o conteúdo, sem o menu lateral (quem navega é o Janus). -->
<template>
  <div class="flex h-screen w-screen">
    <div class="flex h-full flex-1 flex-col overflow-auto bg-surface-base">
      <AppHeader />
      <slot />
    </div>
    <GlobalModals />
    <Settings />
  </div>
</template>

<script setup>
import AppHeader from '@/components/Layouts/AppHeader.vue'
import GlobalModals from '@/components/Modals/GlobalModals.vue'
import Settings from '@/components/Settings/Settings.vue'
import { activeSettingsPage, showSettings } from '@/composables/settings'
import { usersStore } from '@/stores/users'
import { onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()
const { users } = usersStore()

// "Conexões" do Janus chega com ?conexoes=1: abre a janela de conexões depois de saber quem é a pessoa.
onMounted(async () => {
  await router.isReady()
  if (!route.query.conexoes) return
  await users.promise
  activeSettingsPage.value = 'Connections'
  showSettings.value = true
})
</script>
