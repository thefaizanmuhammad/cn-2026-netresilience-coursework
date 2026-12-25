<script setup>
import { nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuth } from './composables/useAuth.js'
import Icon from './components/Icon.vue'

const route = useRoute()
const router = useRouter()
const { user, notice, unavailable, busy, refresh, submit } = useAuth()
const menu = ref(null)
const main = ref(null)
const logoutError = ref('')
let timer

function closeMenu() {
  if (menu.value) menu.value.open = false
}

function dismissMenu() {
  closeMenu()
  menu.value.querySelector('summary').focus()
}

async function logout() {
  logoutError.value = ''
  try {
    await submit('logout')
    await router.replace('/login')
  } catch {
    logoutError.value = 'Could not confirm sign-out. Check your connection and try again.'
  }
}

async function checkSession() {
  if (busy.value || unavailable.value || document.hidden) return
  await refresh()
  if (unavailable.value) return
  if (!user.value && !route.meta.guest) await router.replace('/login')
  if (user.value && route.meta.guest) await router.replace('/profiles')
}

function retry() {
  window.location.reload()
}

onMounted(() => {
  window.addEventListener('focus', checkSession)
  timer = setInterval(() => {
    if (user.value) checkSession()
  }, 60000)
})
onUnmounted(() => {
  window.removeEventListener('focus', checkSession)
  clearInterval(timer)
})

watch(() => route.path, async () => {
  closeMenu()
  logoutError.value = ''
  if (route.path !== '/login') notice.value = ''
  await nextTick()
  main.value.focus()
})
</script>

<template>
  <a class="skip" href="#content">Skip to content</a>
  <header>
    <nav class="container" aria-label="Main">
      <RouterLink class="brand" to="/" translate="no">
        <img src="/mark.svg" alt="" width="32" height="32" />NetResilience
      </RouterLink>
      <template v-if="user && !unavailable">
        <RouterLink class="nav-link" to="/profiles" :class="{ active: route.path.startsWith('/profiles') }">
          <Icon name="profiles" /> Profiles
        </RouterLink>
        <details ref="menu" @keydown.esc="dismissMenu"
          @focusout="!$event.currentTarget.contains($event.relatedTarget) && closeMenu()">
          <summary><Icon name="account" />{{ user.role === 'admin' ? 'Administrator' : 'Account' }}<Icon name="down" /></summary>
          <div class="menu">
            <p>{{ user.email }}<br />{{ user.role === 'admin' ? 'Administrator' : 'User' }}</p>
            <RouterLink to="/change-password" @click="closeMenu">Change password</RouterLink>
            <button :disabled="busy" @click="logout">{{ busy && !route.meta.guest ? 'Please wait…' : 'Sign out' }}</button>
          </div>
        </details>
      </template>
      <RouterLink v-else-if="!unavailable" class="guest-link" :to="route.path === '/login' ? '/register' : '/login'">
        {{ route.path === '/login' ? 'Create account' : 'Sign in' }}
      </RouterLink>
    </nav>
  </header>
  <main id="content" ref="main" class="container" tabindex="-1">
    <p v-if="logoutError" class="error" role="alert">{{ logoutError }}</p>
    <section v-if="unavailable" class="account panel">
      <h1>Connection problem</h1>
      <p role="alert">We couldn’t check your session. Check your connection and try again.</p>
      <button class="button primary retry" @click="retry">Try again</button>
    </section>
    <RouterView v-else-if="route.meta.guest || user" :key="user?.id" />
  </main>
</template>
