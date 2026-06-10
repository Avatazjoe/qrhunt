// src/components/nav.js
import { store } from '../store.js';

const TABS = [
  { id: 'explore', icon: '🗺', label: 'Explore' },
  { id: 'quests',  icon: '⚔️', label: 'Quests'  },
  { id: 'ar',      icon: '🔮', label: 'AR'       },
  { id: 'wallet',  icon: '💳', label: 'Wallet'   },
  { id: 'profile', icon: '🧭', label: 'Profile'  },
];

export function renderNav(container) {
  container.innerHTML = TABS.map(t => `
    <button class="nav-btn" data-tab="${t.id}" aria-label="${t.label}">
      <span class="icon">${t.icon}</span>
      <span>${t.label.toUpperCase()}</span>
    </button>`).join('');

  container.addEventListener('click', e => {
    const btn = e.target.closest('.nav-btn');
    if (btn) window.dispatchEvent(new CustomEvent('qr:navigate', { detail: btn.dataset.tab }));
  });

  store.on('activeTab', tab => {
    container.querySelectorAll('.nav-btn').forEach(b =>
      b.classList.toggle('active', b.dataset.tab === tab));
  });

  const cur = store.get('activeTab') || 'explore';
  container.querySelectorAll('.nav-btn').forEach(b =>
    b.classList.toggle('active', b.dataset.tab === cur));
}
