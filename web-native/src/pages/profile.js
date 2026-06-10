// src/pages/profile.js
import { api, auth } from '../api.js';
import { store, levelProgress } from '../store.js';
import { showToast } from '../components/toast.js';

function navigate(route) {
  window.dispatchEvent(new CustomEvent('qr:navigate', { detail: route }));
}

const FACTION_LABELS = {
  none:'No Faction', explorers:'Explorers', foodies:'Foodies',
  artists:'Artists', historians:'Historians',
};

export async function renderProfile(container) {
  let user = store.get('user');
  _render(container, user);
  const { data, ok } = await api.get('/users/me/');
  if (ok) { store.set('user', data); store.set('xp', data.profile?.xp ?? 0); _render(container, data); }
}

function _render(container, user) {
  if (!user) {
    container.innerHTML = `
      <div style="display:flex;align-items:center;justify-content:center;height:100%;flex-direction:column;gap:16px">
        <span class="spin-sm" style="width:32px;height:32px"></span>
        <div style="font-size:14px;color:var(--text-2)">Loading profile…</div>
      </div>`;
    return;
  }
  const profile  = user.profile ?? {};
  const badges   = user.badges  ?? [];
  const xp       = profile.xp  ?? 0;
  const { pct, next, level } = levelProgress(xp);
  const faction  = FACTION_LABELS[user.faction ?? 'none'] ?? 'No Faction';

  container.innerHTML = `
    <div style="overflow-y:auto;height:100%">
      <div class="profile-hero">
        <div class="avatar">🧭</div>
        <div style="font-size:22px;font-weight:800">${_e(user.username)}</div>
        <div style="font-size:13px;color:var(--text-2);margin-top:3px">${_e(faction)}</div>
        <div class="level-badge">⚡ Level ${level} · ${xp.toLocaleString()} XP</div>
        <div class="xp-row" style="margin-top:12px">
          <div class="xp-track"><div class="xp-fill" style="width:${pct.toFixed(1)}%"></div></div>
          <div class="xp-label">Next level: ${next.toLocaleString()} XP</div>
        </div>
      </div>

      <div class="stats-grid">
        <div class="stat-cell"><div class="stat-val">${profile.anchors_discovered ?? 0}</div><div class="stat-key">Anchors</div></div>
        <div class="stat-cell"><div class="stat-val">${profile.routes_completed ?? 0}</div><div class="stat-key">Routes</div></div>
        <div class="stat-cell"><div class="stat-val">${profile.current_streak_days ?? 0}d</div><div class="stat-key">Streak</div></div>
      </div>

      <div class="section-label">Badges</div>
      <div class="badge-row">
        ${badges.map(b => `
          <div class="badge-item">
            <span class="badge-emoji">${_e(b.badge_emoji || '🏆')}</span>
            <div class="badge-name">${_e(b.badge_name)}</div>
          </div>`).join('')}
        <div class="badge-item badge-locked"><span class="badge-emoji">🔒</span><div class="badge-name">???</div></div>
        <div class="badge-item badge-locked"><span class="badge-emoji">🔒</span><div class="badge-name">???</div></div>
      </div>

      <div class="section-label">Referral</div>
      <div class="card" style="margin:0 16px 16px;display:flex;align-items:center;gap:12px">
        <div style="flex:1">
          <div style="font-size:13px;color:var(--text-2);margin-bottom:6px">Invite friends — both earn 100 XP</div>
          <div style="font-size:20px;font-weight:800;letter-spacing:0.12em;color:var(--primary)">${_e(profile.referral_code || '——')}</div>
        </div>
        <button class="btn btn-sm btn-surface" id="copy-ref" style="flex-shrink:0">Copy</button>
      </div>

      <div class="section-label">Settings</div>
      <div class="settings-row" id="faction-btn">
        <div><div class="settings-label">Faction</div><div class="settings-sub">${_e(faction)}</div></div>
        <span class="settings-chevron">›</span>
      </div>
      <div class="settings-row" id="leaderboard-btn">
        <div><div class="settings-label">🏆 Leaderboard</div><div class="settings-sub">Top explorers</div></div>
        <span class="settings-chevron">›</span>
      </div>
      <div class="settings-row" id="logout-btn" style="border-bottom:none">
        <div><div class="settings-label" style="color:var(--danger)">Log out</div></div>
        <span class="settings-chevron">›</span>
      </div>
    </div>`;

  container.querySelector('#copy-ref')?.addEventListener('click', () => {
    navigator.clipboard?.writeText(profile.referral_code ?? '').then(() => showToast('Referral code copied!'));
  });

  container.querySelector('#logout-btn')?.addEventListener('click', async () => {
    await auth.logout();
    navigate('login');
  });

  container.querySelector('#leaderboard-btn')?.addEventListener('click', () => _showLeaderboard());
  container.querySelector('#faction-btn')?.addEventListener('click', () =>
    _showFactionPicker(user.faction ?? 'none', container, user)
  );
}

async function _showLeaderboard() {
  const overlay = document.createElement('div');
  overlay.style.cssText = 'position:fixed;inset:0;background:rgba(0,0,0,0.75);z-index:800;display:flex;align-items:flex-end';
  overlay.innerHTML = `
    <div style="background:var(--bg-surface);border-radius:24px 24px 0 0;width:100%;max-height:70vh;overflow-y:auto;padding:16px 20px 48px">
      <div class="sheet-handle"></div>
      <div style="font-size:18px;font-weight:800;margin-bottom:16px">🏆 Top Explorers</div>
      <div id="lb-list"><div style="text-align:center;padding:24px"><span class="spin-sm" style="display:inline-block;width:24px;height:24px"></span></div></div>
    </div>`;
  overlay.addEventListener('click', e => { if (e.target === overlay) overlay.remove(); });
  document.body.appendChild(overlay);

  const { data, ok } = await api.get('/users/leaderboard/');
  if (!ok || !data) return;
  const medals = ['🥇','🥈','🥉'];
  overlay.querySelector('#lb-list').innerHTML = data.map((e, i) => `
    <div style="display:flex;align-items:center;gap:12px;padding:10px 0;border-bottom:1px solid var(--border)">
      <div style="width:28px;text-align:center;font-size:16px;font-weight:800">${medals[i] ?? (i+1)}</div>
      <div style="flex:1">
        <div style="font-weight:700;font-size:14px">${_e(e.username)}</div>
        <div style="font-size:11px;color:var(--text-2)">${_e(FACTION_LABELS[e.faction] ?? '')}</div>
      </div>
      <div style="font-weight:800;font-size:15px;color:var(--primary)">${e.xp.toLocaleString()} XP</div>
    </div>`).join('');
}

function _showFactionPicker(current, container, user) {
  const overlay = document.createElement('div');
  overlay.style.cssText = 'position:fixed;inset:0;background:rgba(0,0,0,0.75);z-index:800;display:flex;align-items:flex-end';
  const opts = Object.entries(FACTION_LABELS).filter(([k]) => k !== 'none');
  overlay.innerHTML = `
    <div style="background:var(--bg-surface);border-radius:24px 24px 0 0;width:100%;padding:16px 20px 48px">
      <div class="sheet-handle"></div>
      <div style="font-size:18px;font-weight:800;margin-bottom:16px">Choose Your Faction</div>
      ${opts.map(([key, label]) => `
        <div class="settings-row faction-opt" data-faction="${key}" tabindex="0"
             style="border-radius:12px;margin-bottom:8px;background:var(--bg-high);
                    border:1px solid ${key === current ? 'var(--primary)' : 'var(--border)'}">
          <div class="settings-label">${label}</div>
          ${key === current ? '<span style="color:var(--primary);font-size:18px">✓</span>' : ''}
        </div>`).join('')}
    </div>`;

  overlay.addEventListener('click', async e => {
    const opt = e.target.closest('.faction-opt');
    if (opt) {
      const faction = opt.dataset.faction;
      const { ok } = await api.patch('/users/update_profile/', { faction });
      if (ok) {
        showToast(`Faction: ${FACTION_LABELS[faction]}`);
        user.faction = faction;
        store.set('user', { ...user });
        overlay.remove();
        _render(container, user);   // re-render only the profile content
        return;
      }
    }
    if (e.target === overlay) overlay.remove();
  });

  document.body.appendChild(overlay);
}

function _e(s) {
  return String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}
