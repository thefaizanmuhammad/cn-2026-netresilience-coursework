<script setup>
defineOptions({ inheritAttrs: false })
defineProps({
  label: { type: String, required: true },
  name: { type: String, required: true },
  unit: String,
  error: String,
})
</script>

<template>
  <label>
    <span>{{ label }} <small v-if="unit">({{ unit }})</small></span>
    <input :name="name" autocomplete="off" v-bind="$attrs"
      :aria-invalid="error ? 'true' : undefined" :aria-describedby="error ? name + '-error' : undefined" />
    <span v-if="error" :id="name + '-error'" class="error" role="alert">{{ error }}</span>
  </label>
</template>
