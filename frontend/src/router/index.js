import { createRouter, createWebHistory } from 'vue-router'
import { useAuth } from '../composables/useAuth.js'
import ProfilesView from '../views/ProfilesView.vue'
import CreateProfileView from '../views/CreateProfileView.vue'
import LoginView from '../views/LoginView.vue'
import RegisterView from '../views/RegisterView.vue'
import ChangePasswordView from '../views/ChangePasswordView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', redirect: '/profiles' },
    { path: '/profiles', component: ProfilesView, meta: { title: 'Experiment profiles' } },
    { path: '/profiles/new', component: CreateProfileView, meta: { title: 'New profile' } },
    { path: '/login', component: LoginView, meta: { title: 'Sign in', guest: true } },
    { path: '/register', component: RegisterView, meta: { title: 'Create account', guest: true } },
    { path: '/change-password', component: ChangePasswordView, meta: { title: 'Change password' } },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
  scrollBehavior: () => ({ top: 0 }),
})

const { user, unavailable, refresh, busy } = useAuth()

router.beforeEach(async (to, from) => {
  if (busy.value) return false
  if (!from.matched.length || (user.value && !from.meta.guest)) await refresh()
  // The layout shows a retry screen instead of mounting a protected page.
  if (unavailable.value) return
  if (!user.value && !to.meta.guest) return '/login'
  if (user.value && to.meta.guest) return '/profiles'
})

router.afterEach((to, from, failure) => {
  if (!failure) document.title = to.meta.title + ' · NetResilience'
})

export default router
