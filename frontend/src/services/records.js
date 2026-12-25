import { request } from './api.js'

export const records = {
  list: () => request('/records'),
  create: body => request('/records', { method: 'POST', body }),
}
