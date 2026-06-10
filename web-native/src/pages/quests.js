// src/pages/quests.js — quests with real-time progress from the API
import { api } from '../api.js';

const TYPE_META = {
  daily:     { label: 'Daily',     color: 'var(--accent)',   emoji: '☀️' },
  weekly:    { label: 'Weekly',    color: 'var(--primary)',  emoji: '📅' },
  event:     { label: 'Event',     color: 'var(--warning)',  emoji: '🎉' },
  permanent: { label: 'Permanent', color: 'var(--text-2)',   emoji: '♾️' },
  faction:   { label: 'Faction',   color: 'var(--secondary)',emoji: '⚡' },
};

export async function renderQuests(container) {
  container.innerHTML = `
    <div style="overflow-y:auto;height:100%">
      <div class="page-header">
        ⚔️ Quests
        <span style="font-size:12px;color:var(--text-2);font-weight:500">Complete to earn XP</span>
      </div>
      <div id="quests-body" style="padding:16px">
        <div style="text-align:center;padding:40px">
          <span class="spin-sm" style="display:inline-block;width:28px;height:28px"></span>
        </div>
      </div>
    </div>`;

  const { data, ok } = await api.get('/quests/');
  const body = container.querySelector('#quests-body');

  if (!ok || !data) {
    body.innerHTML = `<div class="empty-state"><div class="emoji">⚔️</div><p>Could not load quests.</p></div>`;
    return;
  }

  const quests = data.results ?? data ?? [];
  if (!quests.length) {
    body.innerHTML = `<div class="empty-state"><div class="emoji">⚔️</div><p>No active quests right now.<br>Check back later!</p></div>`;
    return;
  }

  // Group by type
  const groups = {};
  quests.forEach(q => { (groups[q.quest_type] = groups[q.quest_type] ?? []).push(q); });
  const order = ['daily', 'weekly', 'event', 'faction', 'permanent'];

  body.innerHTML = order
    .filter(t => groups[t])
    .map(type => {
      const meta = TYPE_META[type] ?? TYPE_META.permanent;
      return `
        <div style="margin-bottom:24px">
          <div style="display:flex;align-items:center;gap:8px;margin-bottom:12px">
            <span style="font-size:18px">${meta.emoji}</span>
            <div style="font-size:13px;font-weight:700;color:${meta.color};text-transform:uppercase;letter-spacing:0.08em">${meta.label} Quests</div>
          </div>
          ${groups[type].map(q => _questCard(q)).join('')}
        </div>`;
    }).join('');
}

function _questCard(quest) {
  const prog    = quest.user_progress ?? { is_complete: false, progress_pct: 0, current: 0 };
  const pct     = prog.progress_pct ?? 0;
  const done    = prog.is_complete;
  const target  = quest.conditions?.count ?? 1;
  const current = prog.current ?? 0;
  const meta    = TYPE_META[quest.quest_type] ?? TYPE_META.permanent;

  return `
    <div class="card" style="margin-bottom:12px;opacity:${done ? 0.6 : 1}">
      <div style="display:flex;align-items:flex-start;gap:12px">
        <div style="width:40px;height:40px;border-radius:12px;
                    background:${done ? 'rgba(16,185,129,.15)' : `${meta.color}18`};
                    border:1px solid ${done ? 'rgba(16,185,129,.3)' : `${meta.color}30`};
                    display:flex;align-items:center;justify-content:center;font-size:20px;flex-shrink:0">
          ${done ? '✅' : meta.emoji}
        </div>
        <div style="flex:1;min-width:0">
          <div style="display:flex;align-items:center;justify-content:space-between;gap:8px">
            <div style="font-size:15px;font-weight:700">${_e(quest.title)}</div>
            <div style="font-size:13px;font-weight:800;color:var(--warning);flex-shrink:0">+${quest.reward_xp} XP</div>
          </div>
          <div style="font-size:13px;color:var(--text-2);margin-top:4px;margin-bottom:10px;line-height:1.4">${_e(quest.description)}</div>
          ${!done ? `
            <div style="display:flex;align-items:center;gap:10px">
              <div class="prog-bar" style="flex:1">
                <div class="prog-fill" style="width:${Math.min(pct,100).toFixed(0)}%;background:${meta.color}"></div>
              </div>
              <div style="font-size:12px;color:var(--text-3);flex-shrink:0;font-variant-numeric:tabular-nums">
                ${current}/${target}
              </div>
            </div>` : `
            <div style="font-size:12px;color:var(--accent);font-weight:700">✓ Completed</div>`}
          ${quest.active_until ? `
            <div style="font-size:11px;color:var(--text-3);margin-top:6px">
              Resets ${_fmtDate(quest.active_until)}
            </div>` : ''}
        </div>
      </div>
    </div>`;
}

function _fmtDate(iso) {
  try {
    return new Date(iso).toLocaleDateString('es-ES', { day: 'numeric', month: 'short' });
  } catch { return ''; }
}

function _e(s) {
  return String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}
