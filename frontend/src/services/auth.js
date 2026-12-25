import { request } from './api.js'

export const auth = {
  me: () => request('/auth/me'),
  register: body => request('/auth/register', { method: 'POST', body }),
  login: body => request('/auth/login', { method: 'POST', body }),
  logout: () => request('/auth/logout', { method: 'POST' }),
  changePassword: body => request('/auth/change-password', { method: 'POST', body }),
}
