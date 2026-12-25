<script setup>
import { nextTick, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuth } from '../composables/useAuth.js'
import FormField from './FormField.vue'

const props = defineProps({ action: String, change: Boolean, register: Boolean })
const route = useRoute()
const router = useRouter()
const { notice, busy, unavailable, submit } = useAuth()
const operation = props.change ? 'changePassword' : props.register ? 'register' : 'login'
const errors = ref({})
const message = ref('')
const alert = ref(null)

function validate(fields) {
  const issues = {}
  for (const [name, value] of Object.entries(fields)) {
    if (name === 'email') {
      if (value.length > 254 || !/^[^@\s\0]+@[^@\s\0]+\.[^@\s\0]+$/.test(value)) {
        issues.email = 'Enter a valid email address.'
      }
    } else if (!value) {
      issues[name] = name === 'new_password' ? 'Enter a new password.' : 'Enter your password.'
    } else if (new TextEncoder().encode(value).length > 72) {
      issues[name] = 'Use a password of 72 bytes or fewer. Some characters use more than one byte.'
    }
  }
  return issues
}

function clearError(event) {
  delete errors.value[event.target.name]
  notice.value = ''
  message.value = ''
}

async function send(event) {
  if (busy.value) return
  const form = event.currentTarget
  const fields = Object.fromEntries(new FormData(form))
  if (!props.change) fields.email = fields.email.trim()
  notice.value = ''
  message.value = ''
  errors.value = validate(fields)
  if (!Object.keys(errors.value).length) {
    try {
      await submit(operation, fields)
      if (!unavailable.value) await router.replace(operation === 'login' ? '/profiles' : '/login')
      return
    } catch (error) {
      if (error.status === 400 && Array.isArray(error.details)) {
        for (const issue of error.details) {
          const name = issue.field.at(-1)
          if (Object.hasOwn(fields, name)) errors.value[name] = issue.message
        }
      }
      if (!Object.keys(errors.value).length) {
        message.value = error.status === 400 || error.status === 401 || error.name === 'CookieError'
          ? error.message : 'Could not complete the request. Check your connection and try again.'
      }
    }
  }
  await nextTick()
  const first = form.querySelector('[aria-invalid="true"]')
  if (first) first.focus()
  else alert.value?.focus()
}
</script>

<template>
  <section class="account panel">
    <h1>{{ route.meta.title }}</h1>
    <p v-if="notice" class="notice" role="status">{{ notice }}</p>
    <p v-if="message" ref="alert" class="error" role="alert" tabindex="-1">{{ message }}</p>
    <form novalidate :aria-busy="busy" @submit.prevent="send" @input="clearError">
      <fieldset :disabled="busy">
        <FormField v-if="!change" label="Email address" name="email" type="email"
          autocomplete="username" spellcheck="false" required :error="errors.email" />
        <FormField v-if="change" label="Current password" name="current_password"
          type="password" autocomplete="current-password" required :error="errors.current_password" />
        <FormField :label="change ? 'New password' : 'Password'" :name="change ? 'new_password' : 'password'"
          type="password" :autocomplete="change || register ? 'new-password' : 'current-password'"
          required :error="change ? errors.new_password : errors.password" />
        <button class="button primary" type="submit">
          {{ busy ? 'Please wait…' : action }}
        </button>
      </fieldset>
    </form>
    <slot />
  </section>
</template>
