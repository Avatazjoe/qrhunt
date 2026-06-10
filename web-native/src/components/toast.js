// src/components/toast.js
let _tid = null;

export function showToast(message, type = 'success') {
  const el = document.getElementById('toast');
  if (!el) return;
  clearTimeout(_tid);
  el.textContent = message;
  el.className   = type === 'error' ? 'error show' : 'show';
  _tid = setTimeout(() => { el.className = type === 'error' ? 'error' : ''; }, 3200);
}
