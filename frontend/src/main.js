import { createApp } from 'vue'
import '@fontsource/ibm-plex-sans/latin-400.css'
import '@fontsource/ibm-plex-sans/latin-500.css'
import '@fontsource/ibm-plex-sans/latin-600.css'
import './assets/styles/global.css'
import App from './App.vue'
import router from './router/index.js'

const app = createApp(App).use(router)
// Let the initial redirect settle before enabling focus changes on navigation.
router.isReady().then(() => app.mount('#app'))
