// src/pages/wallet.js — Full loyalty wallet (stamps, coupons, cashback, memberships)
import { api } from '../api.js';
import { store } from '../store.js';
import { showToast } from '../components/toast.js';
import { isWithinRadius } from '../geo.js';

const TABS = ['stamps', 'coupons', 'cashback', 'memberships'];

export async function renderWallet(container) {
  container.innerHTML = `
    <div class="wallet-page">
      <div class="page-header">
        💳 Wallet
        <button class="btn btn-sm btn-surface" id="wallet-refresh" style="width:auto">↻</button>
      </div>

      <div class="wallet-tabs" id="wallet-tabs">
        <button class="w-tab active" data-tab="stamps">🏅 Stamps</button>
        <button class="w-tab" data-tab="coupons">🎟 Coupons</button>
        <button class="w-tab" data-tab="cashback">💰 Cashback</button>
        <button class="w-tab" data-tab="memberships">✨ Members</button>
      </div>

      <div id="wallet-content" style="min-height:200px">
        <div class="ptr" id="wallet-loader" style="display:block;padding:40px">
          <span class="spin-sm" style="margin:0 auto;display:block;width:24px;height:24px"></span>
        </div>
      </div>
    </div>
  `;

  // Tab switching
  container.querySelector('#wallet-tabs').addEventListener('click', e => {
    const btn = e.target.closest('.w-tab');
    if (!btn) return;
    container.querySelectorAll('.w-tab').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    _renderTab(btn.dataset.tab, wallet);
  });

  container.querySelector('#wallet-refresh').addEventListener('click', () => _load());

  let wallet = store.get('wallet');
  if (wallet) _renderTab('stamps', wallet);
  await _load();

  async function _load() {
    const { data, ok } = await api.get('/loyalty/wallet/');
    if (ok) {
      wallet = data;
      store.set('wallet', data);
      const activeTab = container.querySelector('.w-tab.active')?.dataset.tab ?? 'stamps';
      _renderTab(activeTab, wallet);
    }
  }

  function _renderTab(tab, w) {
    const content = container.querySelector('#wallet-content');
    if (!w) { content.innerHTML = '<div class="ptr" style="display:block;padding:40px 24px;text-align:center;color:var(--text-3)">Could not load wallet.</div>'; return; }

    switch (tab) {
      case 'stamps':      content.innerHTML = _stampHTML(w.stamps ?? []);      break;
      case 'coupons':     content.innerHTML = _couponHTML(w.coupons ?? []);     _bindCoupons(content, w.coupons ?? []); break;
      case 'cashback':    content.innerHTML = _cashbackHTML(w.cashback ?? []);  break;
      case 'memberships': content.innerHTML = _memberHTML(w.memberships ?? []); break;
    }
  }
}

// ── Stamps ────────────────────────────────────────────────────────────────
function _stampHTML(stamps) {
  if (!stamps.length) return _empty('🏅', 'No stamp cards yet.\nVisit a business and claim a loyalty stamp anchor to start!');
  return `<div class="scroll-list">${stamps.map(s => {
    const filled = s.current_stamps ?? 0;
    const total  = s.stamps_required ?? 5;
    const pct    = Math.round((filled / total) * 100);
    const dots   = Array.from({ length: total }, (_, i) =>
      `<div class="stamp-dot${i < filled ? ' filled' : ''}"></div>`
    ).join('');
    const doubleTag = s.is_double_stamp_active
      ? '<span class="rarity rarity-uncommon" style="font-size:9px;margin-left:6px">2× ACTIVE</span>' : '';
    return `
      <div class="card stamp-card">
        <div class="stamp-card-header">
          <div class="biz-icon">🍺</div>
          <div>
            <div class="biz-name">${_esc(s.business_name)}</div>
            <div class="biz-sub">${_esc(s.completion_reward_description || 'Collect all stamps for your reward')}${doubleTag}</div>
          </div>
          <div style="margin-left:auto;font-size:15px;font-weight:800;color:var(--warning)">${filled}/${total}</div>
        </div>
        <div class="stamp-grid">${dots}</div>
        <div class="prog-bar"><div class="prog-fill" style="width:${pct}%"></div></div>
      </div>`;
  }).join('')}</div>`;
}

// ── Coupons ───────────────────────────────────────────────────────────────
function _couponHTML(coupons) {
  if (!coupons.length) return _empty('🎟', 'No coupons yet.\nClaim coupon dispenser anchors to unlock them!');
  return `<div class="scroll-list">${coupons.map(c => {
    const exp  = new Date(c.expires_at);
    const days = Math.ceil((exp - Date.now()) / 86_400_000);
    const expLabel = days <= 0 ? 'Expired' : days === 1 ? 'Expires tomorrow' : `Expires in ${days} days`;
    return `
      <div class="card coupon-card" data-coupon-id="${_esc(c.id)}">
        <div class="coupon-inner">
          <div style="font-size:15px;font-weight:700">${_esc(c.title)}</div>
          <div style="font-size:12px;color:var(--text-2);margin-top:3px">${_esc(c.business_name)}</div>
          <div class="coupon-code">${_esc(c.code)}</div>
          <div style="font-size:12px;color:var(--text-2)">Show code to staff for redemption</div>
          <div class="coupon-expire">${expLabel}</div>
          <button class="btn btn-sm btn-primary redeem-btn"
                  style="margin-top:14px"
                  data-coupon-id="${_esc(c.id)}"
                  data-code="${_esc(c.code)}">
            Redeem at venue
          </button>
        </div>
      </div>`;
  }).join('')}</div>`;
}

function _bindCoupons(container, coupons) {
  container.querySelectorAll('.redeem-btn').forEach(btn => {
    btn.addEventListener('click', () => _redeemCoupon(btn.dataset.code, btn.dataset.couponId, btn));
  });
}

async function _redeemCoupon(code, couponId, btn) {
  const lat = store.get('userLat'), lng = store.get('userLng');
  if (!lat) { showToast('GPS required to redeem at venue', 'error'); return; }

  btn.disabled  = true;
  btn.innerHTML = '<span class="spin-sm"></span> Redeeming…';

  const { data, ok } = await api.post('/loyalty/coupons/redeem/', { code, latitude: lat, longitude: lng });

  if (ok) {
    btn.closest('.coupon-card').style.opacity = '0.4';
    btn.textContent = '✓ Redeemed';
    showToast('Coupon redeemed! Enjoy 🎉');
    // Update store wallet
    const w = store.get('wallet');
    if (w) {
      w.coupons = (w.coupons ?? []).filter(c => c.id !== couponId);
      store.set('wallet', { ...w });
    }
  } else {
    const msg = data?.error?.message ?? 'Must be inside the venue to redeem.';
    showToast(msg, 'error');
    btn.disabled  = false;
    btn.textContent = 'Redeem at venue';
  }
}

// ── Cashback ──────────────────────────────────────────────────────────────
function _cashbackHTML(cashback) {
  if (!cashback.length) return _empty('💰', 'No cashback balance yet.\nVisit participating businesses to earn.');
  const total = cashback.reduce((s, c) => s + parseFloat(c.pending_balance ?? 0), 0);
  return `
    <div class="scroll-list">
      <div class="card" style="text-align:center;padding:24px 20px;background:rgba(245,158,11,.07);border-color:rgba(245,158,11,.25)">
        <div class="t-label" style="color:var(--warning)">Total available cashback</div>
        <div class="cashback-amount">€${total.toFixed(2)}</div>
        <div style="font-size:13px;color:var(--text-2)">Redeemable at participating venues</div>
      </div>
      ${cashback.map(c => `
        <div class="card">
          <div class="flex items-center gap-3">
            <div class="biz-icon">🏪</div>
            <div>
              <div class="biz-name">${_esc(c.business_name)}</div>
              <div class="biz-sub">€${parseFloat(c.total_earned ?? 0).toFixed(2)} earned total</div>
            </div>
            <div style="margin-left:auto">
              <div style="font-size:22px;font-weight:800;color:var(--warning)">€${parseFloat(c.pending_balance ?? 0).toFixed(2)}</div>
              <div style="font-size:10px;color:var(--text-3);text-align:right">pending</div>
            </div>
          </div>
        </div>`).join('')}
    </div>`;
}

// ── Memberships ───────────────────────────────────────────────────────────
function _memberHTML(memberships) {
  if (!memberships.length) return _empty('✨', 'No active memberships.\nAsk your favourite venue about their monthly pass.');
  return `<div class="scroll-list">${memberships.map(m => {
    const exp = new Date(m.expires_at);
    return `
      <div class="card membership-card">
        <span class="membership-active">${m.is_currently_valid ? 'ACTIVE' : 'EXPIRED'}</span>
        <div class="membership-tier">${_esc(m.tier_name)}</div>
        <div style="font-size:16px;font-weight:700;margin-bottom:4px">${_esc(m.business_name)}</div>
        <div class="membership-perks">${Object.values(m.benefits ?? {}).join(' · ') || 'Premium benefits'}</div>
        <div class="membership-price">€${m.price_monthly}/mo · Renews ${exp.toLocaleDateString('es-ES')}</div>
      </div>`;
  }).join('')}</div>`;
}

// ── Helpers ───────────────────────────────────────────────────────────────
function _empty(emoji, text) {
  return `<div class="empty-state"><div class="emoji">${emoji}</div><p>${text.replace('\n', '<br>')}</p></div>`;
}
function _esc(str) {
  return String(str ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}
