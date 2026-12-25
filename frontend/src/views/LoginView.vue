<script setup>
import AccountForm from '../components/AccountForm.vue'
</script>

<template>
  <AccountForm action="Sign in">
    <RouterLink to="/register">Create an account</RouterLink>
  </AccountForm>
</template>
