<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import Icon from '../components/Icon.vue'
import { records } from '../services/records.js'
import { useAuth } from '../composables/useAuth.js'

const router = useRouter()
const { user } = useAuth()
const profiles = ref([])
const loading = ref(true)
const failed = ref(false)
const savedId = history.state?.savedId
if (savedId) history.replaceState({ ...history.state, savedId: null }, '')

async function load() {
  loading.value = true
  failed.value = false
  try {
    const rows = await records.list()
    // The API scopes queries by owner. Never render another account's response.
    profiles.value = rows.filter(row => row.owner_id === user.value?.id)
      .map(({ id, name, protocol, latency_ms, packet_loss_pct, bandwidth_kbps, duration_seconds }) =>
        ({ id, name, protocol, latency_ms, packet_loss_pct, bandwidth_kbps, duration_seconds }))
      .reverse()
  } catch (error) {
    if (error.status === 401) await router.replace('/login')
    else failed.value = true
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<template>
  <div class="page-heading">
    <div>
      <h1>Experiment profiles</h1>
      <p>Configure network conditions for TCP and UDP experiments.</p>
    </div>
    <RouterLink class="button primary" to="/profiles/new"><Icon name="plus" />New profile</RouterLink>
  </div>
  <p v-if="savedId && profiles.some(row => row.id === savedId)" class="notice" role="status">Profile saved.</p>
  <section class="panel" aria-label="Experiment profiles">
    <p v-if="loading" class="empty" role="status">Loading profiles…</p>
    <div v-else-if="failed" class="empty">
      <p role="alert">Couldn’t load your profiles. Check your connection and try again.</p>
      <button class="button" @click="load">Try again</button>
    </div>
    <div v-else-if="!profiles.length" class="empty">
      <img src="/topology.svg" width="216" height="119" alt="" />
      <h2>No profiles yet</h2>
      <p>Create a profile to save your first set of network conditions.</p>
    </div>
    <table v-else aria-label="Saved experiment profiles">
      <thead>
        <tr>
          <th scope="col">Profile name</th><th scope="col">Protocol</th><th scope="col">Latency</th>
          <th scope="col">Packet loss</th><th scope="col">Bandwidth</th><th scope="col">Duration</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="row in profiles" :key="row.id">
          <th scope="row">{{ row.name }}</th>
          <td data-label="Protocol">{{ row.protocol.toUpperCase() }}</td>
          <td data-label="Latency">{{ row.latency_ms }} ms</td>
          <td data-label="Packet loss">{{ row.packet_loss_pct }}%</td>
          <td data-label="Bandwidth">{{ row.bandwidth_kbps === null ? 'Not set' : row.bandwidth_kbps + ' kbps' }}</td>
          <td data-label="Duration">{{ row.duration_seconds }} s</td>
        </tr>
      </tbody>
    </table>
  </section>
</template>
