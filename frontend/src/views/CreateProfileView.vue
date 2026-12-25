<script setup>
import { nextTick, ref } from 'vue'
import { onBeforeRouteLeave, useRouter } from 'vue-router'
import FormField from '../components/FormField.vue'
import Icon from '../components/Icon.vue'
import { records } from '../services/records.js'

const router = useRouter()
const saving = ref(false)
const errors = ref({})
const message = ref('')
const maxInt = 2147483647

onBeforeRouteLeave(to => !saving.value || to.meta.guest)

function validate(form) {
  const fields = Object.fromEntries(new FormData(form))
  const issues = {}
  fields.name = fields.name.trim()
  if (!fields.name || [...fields.name].length > 100 || fields.name.includes('\0')) {
    issues.name = 'Enter a name between 1 and 100 characters.'
  }

  for (const input of form.querySelectorAll('input[type="number"]')) {
    if (!input.validity.valid) {
      issues[input.name] = input.name === 'packet_loss_pct'
        ? 'Enter a percentage from 0 to 100.'
        : 'Enter a whole number from ' + input.min + ' to ' + input.max + '.'
    }
    fields[input.name] = input.value === '' ? null : input.valueAsNumber
  }

  const phone = fields.contact_phone.trim()
  if (phone && (phone.length < 3 || phone.length > 32 || !/^\+?[0-9][0-9 ()-]*$/.test(phone))) {
    issues.contact_phone = 'Use 3–32 characters. Start with a digit or + and a digit, then use digits, spaces, brackets or hyphens.'
  }
  fields.contact_phone = phone || null
  errors.value = issues
  return fields
}

async function save(event) {
  if (saving.value) return
  const form = event.currentTarget
  message.value = ''
  const profile = validate(form)
  if (!Object.keys(errors.value).length) {
    saving.value = true
    try {
      const saved = await records.create(profile)
      saving.value = false
      await router.push({ path: '/profiles', state: { savedId: saved.id } })
      return
    } catch (error) {
      saving.value = false
      if (error.status === 401) {
        await router.replace('/login')
        return
      }
      for (const issue of error.details ?? []) {
        const name = issue.field.at(-1)
        if (Object.hasOwn(profile, name)) errors.value[name] = issue.message
      }
      if (!Object.keys(errors.value).length) {
        message.value = 'Could not confirm the save. Check your profiles before trying again.'
      }
    }
  }
  await nextTick()
  form.querySelector('[aria-invalid="true"], [role="alert"][tabindex]')?.focus()
}
</script>

<template>
  <div class="editor">
    <RouterLink to="/profiles" class="back"><Icon name="back" />Profiles</RouterLink>
    <h1>New profile</h1>
    <p>Save network settings for a TCP or UDP experiment.</p>
    <form class="panel" novalidate :aria-busy="saving" @submit.prevent="save"
      @input="delete errors[$event.target.name]">
      <fieldset class="grid" :disabled="saving">
        <legend>Profile details</legend>
        <FormField label="Profile name" name="name" required :error="errors.name" />
        <label>Protocol
          <select name="protocol" required :aria-invalid="errors.protocol ? 'true' : undefined">
            <option value="tcp">TCP</option>
            <option value="udp">UDP</option>
          </select>
          <span v-if="errors.protocol" role="alert" class="error">{{ errors.protocol }}</span>
        </label>
        <FormField label="Contact phone · optional" name="contact_phone" type="tel"
          :error="errors.contact_phone" />
      </fieldset>
      <fieldset class="grid" :disabled="saving">
        <legend>Network conditions</legend>
        <FormField label="Latency" name="latency_ms" unit="ms" type="number" min="0" :max="maxInt"
          required :error="errors.latency_ms" />
        <FormField label="Packet loss" name="packet_loss_pct" unit="%" type="number"
          min="0" max="100" step="any" required :error="errors.packet_loss_pct" />
        <FormField label="Bandwidth · optional" name="bandwidth_kbps" unit="kbps" type="number"
          min="1" :max="maxInt" :error="errors.bandwidth_kbps" />
        <FormField label="Duration" name="duration_seconds" unit="s" type="number" min="1"
          :max="maxInt" required :error="errors.duration_seconds" />
      </fieldset>
      <p v-if="message" class="error grid" role="alert" tabindex="-1">{{ message }}</p>
      <div class="actions">
        <RouterLink v-if="!saving" class="button" to="/profiles">Cancel</RouterLink>
        <button class="button primary" :disabled="saving">{{ saving ? 'Saving…' : 'Save profile' }}</button>
      </div>
    </form>
  </div>
</template>
