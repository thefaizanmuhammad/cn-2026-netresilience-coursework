import { ref } from 'vue'
import { auth } from '../services/auth.js'

const user = ref(null)
const notice = ref('')
const unavailable = ref(false)
const busy = ref(false)
let revision = 0

function clearSession(message) {
  revision++
  user.value = null
  unavailable.value = false
  notice.value = message
}

// Only a 401 from /me establishes that the session is missing.
// Ignore checks that started before a newer login or logout.
async function refresh() {
  const check = ++revision
  try {
    const current = await auth.me()
    if (check !== revision) return
    user.value = current
    unavailable.value = false
  } catch (error) {
    if (check !== revision) return
    if (error.status === 401) {
      clearSession(user.value ? 'Your session ended. Please sign in again.' : notice.value)
    } else {
      unavailable.value = true
    }
  }
}

async function submit(action, body) {
  busy.value = true
  revision++
  notice.value = ''
  try {
    await auth[action](body)
    if (action === 'login') {
      await refresh()
      if (!user.value && !unavailable.value) {
        const error = new Error('Sign-in could not be confirmed. Check that cookies are enabled.')
        error.name = 'CookieError'
        throw error
      }
    } else if (action === 'register') {
      notice.value = 'Account created. Sign in with your new credentials.'
    } else {
      clearSession(action === 'logout' ? 'You’ve signed out.' : 'Password changed. Sign in with your new password.')
    }
  } catch (error) {
    if (action === 'changePassword' && error.status === 401) {
      await refresh()
      if (!user.value || unavailable.value) return
    }
    throw error
  } finally {
    busy.value = false
  }
}

export function useAuth() {
  return { user, notice, unavailable, busy, refresh, submit }
}
