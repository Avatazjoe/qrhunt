// src/pages/routes.js — neighbourhood routes with live checkpoint progress
import { api } from '../api.js';
import { store } from '../store.js';
import { showToast } from '../components/toast.js';
import { isWithinRadius } from '../geo.js';

export async function renderRoutes(container) {
  container.innerHTML = `
    <div style="overflow-y:auto;height:100%">
      <div class="page-header">
        🗺 Routes
        <span style="font-size:12px;color:var(--text-2);font-weight:500">Lavapiés trails</span>
      </div>
      <div id="routes-body" style="padding:16px">
        <div style="text-align:center;padding:40px">
          <span class="spin-sm" style="display:inline-block;width:28px;height:28px"></span>
        </div>
      </div>
    </div>`;

  const [routesRes, progressRes] = await Promise.all([
    api.get('/routes/'),
    api.get('/routes/my_progress/'),
  ]);

  const routes   = routesRes.ok   ? (routesRes.data?.results   ?? routesRes.data   ?? []) : [];
  const progress = progressRes.ok ? (progressRes.data           ?? []) : [];
  const progMap  = Object.fromEntries(progress.map(p => [p.route_id, p]));

  const body = container.querySelector('#routes-body');
  if (!routes.length) {
    body.innerHTML = `<div class="empty-state"><div class="emoji">🗺</div><p>No routes available yet.</p></div>`;
    return;
  }

  body.innerHTML = routes.map(route => {
    const prog     = progMap[route.id] ?? { is_complete: false, progress_pct: 0 };
    const pct      = prog.progress_pct ?? 0;
    const complete = prog.is_complete;
    const diffColor = { easy:'var(--accent)', medium:'var(--warning)', hard:'var(--danger)' };
    return `
      <div class="card" style="margin-bottom:14px;cursor:pointer" data-route-id="${_e(route.id)}">
        <div style="display:flex;align-items:flex-start;gap:12px">
          <div style="font-size:32px;flex-shrink:0">
            ${{ graffiti:'🎨', sculpture:'🗿', historical:'📜', cultural:'🎭', food:'🍽', nightlife:'🌙' }[route.route_type] ?? '🗺'}
          </div>
          <div style="flex:1;min-width:0">
            <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
              <div style="font-size:16px;font-weight:800">${_e(route.title)}</div>
              ${complete ? '<span style="background:rgba(16,185,129,.15);border:1px solid rgba(16,185,129,.3);color:var(--accent);padding:2px 8px;border-radius:20px;font-size:10px;font-weight:700">DONE</span>' : ''}
            </div>
            <div style="font-size:12px;color:var(--text-2);margin-top:3px;margin-bottom:10px;line-height:1.4">${_e(route.description ?? '')}</div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px">
              <span class="pill">🏆 ${route.completion_xp} XP</span>
              <span class="pill">⏱ ${route.estimated_duration_min} min</span>
              <span class="pill" style="color:${diffColor[route.difficulty] ?? 'inherit'}">${(route.difficulty ?? '').toUpperCase()}</span>
              <span class="pill">📍 ${route.checkpoint_count ?? (route.checkpoints?.length ?? 0)} stops</span>
            </div>
            ${!complete ? `
              <div class="prog-bar"><div class="prog-fill" style="width:${pct.toFixed(0)}%;background:var(--primary)"></div></div>
              <div style="font-size:11px;color:var(--text-3);margin-top:4px">${pct.toFixed(0)}% complete</div>` : ''}
          </div>
        </div>
        ${route.completion_badge_name ? `
          <div style="margin-top:12px;padding-top:12px;border-top:1px solid var(--border);font-size:13px;color:var(--text-2)">
            ${route.completion_badge_emoji ?? '🏆'} Complete to earn <strong>${_e(route.completion_badge_name)}</strong>
          </div>` : ''}
      </div>`;
  }).join('');

  // Open detail on card tap
  body.querySelectorAll('[data-route-id]').forEach(card => {
    card.addEventListener('click', () => {
      const route = routes.find(r => r.id === card.dataset.routeId);
      if (route) _openRouteDetail(route, progMap[route.id] ?? {});
    });
  });
}

function _openRouteDetail(route, progress) {
  const completedIds = new Set(progress.completed_checkpoints ?? []);
  const overlay = document.createElement('div');
  overlay.style.cssText = 'position:fixed;inset:0;background:rgba(0,0,0,0.8);z-index:700;display:flex;align-items:flex-end';

  const checkpoints = route.checkpoints ?? [];
  overlay.innerHTML = `
    <div style="background:var(--bg-surface);border-radius:24px 24px 0 0;width:100%;
                max-height:80vh;overflow-y:auto;padding:16px 20px 48px">
      <div class="sheet-handle"></div>
      <div style="font-size:20px;font-weight:800;margin-bottom:4px">${_e(route.title)}</div>
      <div style="font-size:13px;color:var(--text-2);margin-bottom:20px">${_e(route.description ?? '')}</div>

      <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:20px">
        <span class="pill">🏆 ${route.completion_xp} XP on completion</span>
        ${route.completion_badge_name ? `<span class="pill">${route.completion_badge_emoji ?? '🏆'} ${_e(route.completion_badge_name)}</span>` : ''}
      </div>

      <div style="font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:0.08em;color:var(--text-3);margin-bottom:12px">Checkpoints</div>

      ${checkpoints.map((cp, i) => {
        const done = completedIds.has(cp.id);
        return `
          <div style="display:flex;gap:12px;margin-bottom:16px">
            <div style="display:flex;flex-direction:column;align-items:center;gap:4px">
              <div style="width:32px;height:32px;border-radius:50%;background:${done ? 'var(--accent)' : 'var(--bg-high)'};
                          border:2px solid ${done ? 'var(--accent)' : 'var(--border)'};
                          display:flex;align-items:center;justify-content:center;font-size:14px;flex-shrink:0">
                ${done ? '✓' : (i + 1)}
              </div>
              ${i < checkpoints.length - 1 ? `<div style="width:2px;flex:1;background:${done ? 'var(--accent)' : 'var(--border)'};min-height:20px"></div>` : ''}
            </div>
            <div style="flex:1;padding-bottom:8px">
              <div style="font-weight:700;font-size:14px;${done ? 'color:var(--accent)' : ''}">${_e(cp.anchor_title ?? `Checkpoint ${i+1}`)}</div>
              ${cp.hint_text ? `<div style="font-size:12px;color:var(--text-2);margin-top:3px">${_e(cp.hint_text)}</div>` : ''}
              ${cp.anchor_lat && cp.anchor_lng ? `
                <button class="btn btn-sm btn-surface check-in-btn" style="margin-top:8px;width:auto"
                        data-cp-id="${_e(cp.id)}"
                        data-route-id="${_e(route.id)}"
                        data-lat="${cp.anchor_lat}" data-lng="${cp.anchor_lng}"
                        ${done ? 'disabled' : ''}>
                  ${done ? '✓ Done' : 'Check in here'}
                </button>` : ''}
            </div>
          </div>`;
      }).join('')}
    </div>`;

  overlay.addEventListener('click', e => { if (e.target === overlay) overlay.remove(); });

  // Check-in button handler
  overlay.querySelectorAll('.check-in-btn').forEach(btn => {
    btn.addEventListener('click', async () => {
      const lat = store.get('userLat'), lng = store.get('userLng');
      if (!lat) { showToast('GPS required', 'error'); return; }

      const cpLat = parseFloat(btn.dataset.lat), cpLng = parseFloat(btn.dataset.lng);
      if (!isWithinRadius(lat, lng, cpLat, cpLng, 40)) {
        showToast(`Move closer to checkpoint ${btn.textContent.trim()}`, 'error'); return;
      }

      btn.disabled = true; btn.innerHTML = '<span class="spin-sm"></span>';
      const { data, ok } = await api.post(`/routes/${btn.dataset.routeId}/complete_checkpoint/`, {
        checkpoint_id: btn.dataset.cpId,
      });

      if (ok) {
        btn.textContent = '✓ Done';
        showToast(data.is_complete ? `🎉 Route complete! +${data.xp_awarded} XP` : 'Checkpoint reached!');
        if (data.is_complete) overlay.remove();
      } else {
        btn.disabled = false; btn.textContent = 'Check in here';
        showToast('Could not complete checkpoint.', 'error');
      }
    });
  });

  document.body.appendChild(overlay);
}

function _e(s) {
  return String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}
