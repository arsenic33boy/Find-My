'use strict';
const $ = id => document.getElementById(id);
const {toFa, todayJalali, validateListing} = Validators;
let user, mine = false, revision = 0, timer;
const staff = () => user?.role === 'STAFF';
const base = () => staff() ? '/staff/listings' : '/listings';
const formatDate = parts => toFa(parts.map((n,i) => String(n).padStart(i===0 ? 4 : 2,'0')).join('/'));

function notify(message) {
  clearTimeout(timer);
  $('notice').textContent = message;
  $('notice').hidden = false;
  timer = setTimeout(() => $('notice').hidden = true, 6000);
}

async function api(path, method = 'GET', body) {
  const headers = {};
  if (method !== 'GET') headers['X-CSRFToken'] = (await api('/csrf-token')).csrf_token;
  if (body) headers['Content-Type'] = 'application/json';
  const response = await fetch('/api' + path, {method, headers, body: JSON.stringify(body)});
  const data = await response.json();
  if (!response.ok) {
    if (response.status === 401 && path !== '/auth/login') showLogin();
    const error = data.error;
    const messages = {
      INVALID_CREDENTIALS:'ایمیل یا رمز عبور صحیح نیست.',
      UNAUTHORIZED:'لطفاً دوباره وارد شوید.',
      ALREADY_RETURNED:'این وسیله قبلاً بازگردانده شده است.',
      CSRF_FAILED:'نشست تغییر کرده است. دوباره تلاش کنید.'
    };
    throw new Error(messages[error.code] || Object.values(error.fields || {}).join(' ') || error.message);
  }
  return data;
}
