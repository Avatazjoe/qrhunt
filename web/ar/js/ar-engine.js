/**
 * qrevents Hunt — AR Engine
 * Handles:
 * - GPS tracking (Geolocation API)
 * - Anchor fetching from backend API
 * - A-Frame entity spawning (gps-new-entity-place)
 * - Tap-to-inspect anchor detail popup
 * - JWT-authenticated reward claiming
 */

/* ─── Config ─────────────────────────────────────────────────────────────── */
const CONFIG = {
  API_BASE: window.AR_API_BASE || "https://api.qrevents.app/api/v1",
  NEARBY_RADIUS_M: 200,
  FETCH_INTERVAL_MS: 15000,
  GPS_OPTIONS: { enableHighAccuracy: true, maximumAge: 5000, timeout: 10000 },
  CLAIM_RADIUS_M: 30,
};

/* ─── State ──────────────────────────────────────────────────────────────── */
let state = {
  userLat: null,
  userLng: null,
  accuracy: null,
  anchors: [],
  selectedAnchor: null,
  spawnedIds: new Set(),
  watchId: null,
  fetchTimer: null,
  token: getToken(),
};

/* ─── Utilities ──────────────────────────────────────────────────────────── */
function getToken() {
  try { return localStorage.getItem("qrevents_access_token") || ""; } catch { return ""; }
}

function apiHeaders() {
  const h = { "Content-Type": "application/json" };
  if (state.token) h["Authorization"] = `Bearer ${state.token}`;
  return h;
}

function haversineDistance(lat1, lng1, lat2, lng2) {
  const R = 6371000;
  const toRad = d => (d * Math.PI) / 180;
  const dLat = toRad(lat2 - lat1);
  const dLng = toRad(lng2 - lng1);
  const a = Math.sin(dLat / 2) ** 2
    + Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLng / 2) ** 2;
  return 2 * R * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

function rarityColor(rarity) {
  return { common: "#6B7280", uncommon: "#10B981", rare: "#3B82F6", epic: "#8B5CF6", legendary: "#F59E0B" }[rarity] || "#6B7280";
}

function modelForType(type) {
  return { reward: "#reward-model", lore: "#lore-model", loyalty_stamp: "#stamp-model", coupon_dispenser: "#coupon-model" }[type] || "#default-model";
}

/* ─── GPS ────────────────────────────────────────────────────────────────── */
function startGPS() {
  if (!navigator.geolocation) {
    setHudGPS("❌ GPS N/A");
    return;
  }
  state.watchId = navigator.geolocation.watchPosition(
    onPosition,
    onGPSError,
    CONFIG.GPS_OPTIONS
  );
}

function onPosition(pos) {
  state.userLat = pos.coords.latitude;
  state.userLng = pos.coords.longitude;
  state.accuracy = pos.coords.accuracy;

  setHudGPS(`🛰 ±${Math.round(state.accuracy)}m`);

  // Start periodic fetching once we have a position
  if (!state.fetchTimer) {
    fetchNearbyAnchors();
    state.fetchTimer = setInterval(fetchNearbyAnchors, CONFIG.FETCH_INTERVAL_MS);
  }

  // Update claim button state if popup is open
  if (state.selectedAnchor) updateClaimButton();

  // Send position to Flutter host (if inside WebView)
  postToFlutter({ type: "location_update", lat: state.userLat, lng: state.userLng });
}

function onGPSError(err) {
  setHudGPS(`⚠ GPS: ${err.message}`);
}

/* ─── Anchor Fetching ────────────────────────────────────────────────────── */
async function fetchNearbyAnchors() {
  if (state.userLat === null) return;
  try {
    const url = `${CONFIG.API_BASE}/anchors/nearby/?lat=${state.userLat}&lng=${state.userLng}&radius=${CONFIG.NEARBY_RADIUS_M}`;
    const res = await fetch(url, { headers: apiHeaders() });
    if (!res.ok) return;
    const json = await res.json();
    state.anchors = json.results || [];
    updateHudAnchors(state.anchors.length);
    spawnAnchorEntities(state.anchors);
  } catch (err) {
    console.warn("[AR] Fetch anchors failed:", err);
  }
}

/* ─── A-Frame Entity Spawning ────────────────────────────────────────────── */
function spawnAnchorEntities(anchors) {
  const container = document.getElementById("ar-anchors");

  anchors.forEach(anchor => {
    if (state.spawnedIds.has(anchor.id)) return;
    state.spawnedIds.add(anchor.id);

    const entity = document.createElement("a-entity");

    // GPS placement
    entity.setAttribute("gps-new-entity-place", `latitude: ${anchor.lat}; longitude: ${anchor.lng}`);

    // 3D model
    if (anchor.asset_url) {
      entity.setAttribute("gltf-model", anchor.asset_url);
    } else {
      entity.setAttribute("gltf-model", modelForType(anchor.type));
    }

    // Scale and animation
    const scale = (anchor.asset_scale || 1.0) * 2;
    entity.setAttribute("scale", `${scale} ${scale} ${scale}`);
    entity.setAttribute("animation", "property: rotation; to: 0 360 0; dur: 4000; easing: linear; loop: true");

    // Rarity glow
    entity.setAttribute("id", `anchor-${anchor.id}`);
    entity.dataset.anchorId = anchor.id;

    // Tap handler
    entity.addEventListener("click", () => openAnchorPopup(anchor));

    container.appendChild(entity);
  });
}

/* ─── Popup ──────────────────────────────────────────────────────────────── */
function openAnchorPopup(anchor) {
  state.selectedAnchor = anchor;

  document.getElementById("popup-title").textContent = anchor.title;
  document.getElementById("popup-desc").textContent = `Discover this ${anchor.type.replace(/_/g, " ")} in Lavapiés.`;
  document.getElementById("popup-xp").textContent = `🏆 ${anchor.xp} XP`;
  document.getElementById("popup-radius").textContent = `📍 ${anchor.radius}m radius`;
  document.getElementById("popup-type").textContent = anchor.type.replace(/_/g, " ").replace(/\b\w/g, l => l.toUpperCase());

  const rarityBadge = document.getElementById("popup-rarity-badge");
  rarityBadge.textContent = (anchor.rarity || "common").toUpperCase();
  rarityBadge.className = `popup-rarity rarity-${anchor.rarity || "common"}`;

  updateClaimButton();
  document.getElementById("anchor-popup").classList.add("show");
}

function closePopup() {
  document.getElementById("anchor-popup").classList.remove("show");
  state.selectedAnchor = null;
}

function updateClaimButton() {
  const btn = document.getElementById("claim-btn");
  if (!state.selectedAnchor || state.userLat === null) {
    btn.disabled = true;
    btn.textContent = "GPS Required";
    return;
  }
  const dist = haversineDistance(
    state.userLat, state.userLng,
    state.selectedAnchor.lat, state.selectedAnchor.lng
  );
  if (dist <= CONFIG.CLAIM_RADIUS_M) {
    btn.disabled = false;
    btn.textContent = `Claim Reward (${Math.round(dist)}m)`;
  } else {
    btn.disabled = true;
    btn.textContent = `Move Closer — ${Math.round(dist)}m away`;
  }
}

/* ─── Claim ──────────────────────────────────────────────────────────────── */
async function claimAnchor() {
  if (!state.selectedAnchor || !state.token) return;
  const btn = document.getElementById("claim-btn");
  btn.disabled = true;
  btn.textContent = "Claiming…";

  try {
    const res = await fetch(`${CONFIG.API_BASE}/anchors/${state.selectedAnchor.id}/claim/`, {
      method: "POST",
      headers: apiHeaders(),
      body: JSON.stringify({ latitude: state.userLat, longitude: state.userLng }),
    });

    const json = await res.json();

    if (res.ok) {
      showToast(`✓ +${json.xp_awarded} XP earned!`);
      closePopup();
      removeEntity(state.selectedAnchor.id);
      postToFlutter({ type: "anchor_claimed", xp: json.xp_awarded, anchor_id: state.selectedAnchor.id });
    } else {
      const msg = json.error?.message || "Claim failed. Try again.";
      btn.textContent = msg;
      btn.disabled = false;
    }
  } catch (err) {
    btn.textContent = "Network error — retry";
    btn.disabled = false;
  }
}

function removeEntity(anchorId) {
  const el = document.getElementById(`anchor-${anchorId}`);
  if (el) el.parentNode.removeChild(el);
  state.spawnedIds.delete(anchorId);
}

/* ─── Flutter Bridge ────────────────────────────────────────────────────── */
function postToFlutter(data) {
  try {
    if (window.FlutterChannel) {
      window.FlutterChannel.postMessage(JSON.stringify(data));
    }
  } catch {}
}

function handleClose() {
  postToFlutter({ type: "close_ar" });
  // Fallback: go back
  window.history.back();
}

/* ─── HUD helpers ────────────────────────────────────────────────────────── */
function setHudGPS(text) { document.getElementById("hud-gps").textContent = text; }
function updateHudAnchors(count) {
  document.getElementById("hud-anchors").textContent = `📍 ${count} anchor${count !== 1 ? "s" : ""}`;
}

/* ─── Toast ──────────────────────────────────────────────────────────────── */
function showToast(msg) {
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.classList.add("show");
  setTimeout(() => t.classList.remove("show"), 3000);
}

/* ─── Boot ───────────────────────────────────────────────────────────────── */
window.addEventListener("load", () => {
  // Hide loading screen once A-Frame is ready
  const scene = document.getElementById("ar-scene");
  scene.addEventListener("loaded", () => {
    document.getElementById("ar-loading").style.display = "none";
  });

  // Inject token from Flutter if available
  if (window.AR_TOKEN) state.token = window.AR_TOKEN;

  startGPS();

  // Close popup on background tap
  document.getElementById("anchor-popup").addEventListener("click", (e) => {
    if (e.target === e.currentTarget) closePopup();
  });
});

// Keep GPS button state updated every 2s while popup is open
setInterval(() => { if (state.selectedAnchor) updateClaimButton(); }, 2000);
