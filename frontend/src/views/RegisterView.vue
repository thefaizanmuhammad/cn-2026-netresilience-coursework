<script setup>
import AccountForm from '../components/AccountForm.vue'
</script>

<template>
  <AccountForm action="Create account" register>
    <RouterLink to="/login">Sign in to an existing account</RouterLink>
  </AccountForm>
</template>
