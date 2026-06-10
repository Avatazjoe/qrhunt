// src/pages/auth.js — Login and Register
import { auth } from '../api.js';

function navigate(route) {
  window.dispatchEvent(new CustomEvent('qr:navigate', { detail: route }));
}

export function renderLogin(container) {
  container.innerHTML = `
    <div class="auth-page animate-fade">
      <div class="auth-wordmark">qr<em>hunt</em></div>
      <p class="auth-tagline">Explore Lavapiés. Collect rewards.</p>
      <h1 class="auth-title">Welcome back</h1>
      <div class="auth-error" id="login-error"></div>
      <form class="auth-form" id="login-form" novalidate>
        <div class="input-wrap">
          <label for="login-email">Email</label>
          <input class="input" id="login-email" type="email" autocomplete="email"
                 placeholder="you@example.com" required>
          <div class="field-error" id="login-email-err">Enter a valid email</div>
        </div>
        <div class="input-wrap">
          <label for="login-pw">Password</label>
          <input class="input" id="login-pw" type="password" autocomplete="current-password"
                 placeholder="••••••••" required minlength="8">
          <div class="field-error" id="login-pw-err">At least 8 characters</div>
        </div>
        <button class="btn btn-primary" type="submit" id="login-btn">Sign In</button>
      </form>
      <p class="auth-link">Don't have an account?
        <span id="to-register" style="cursor:pointer;color:var(--primary);font-weight:700">Create one</span>
      </p>
    </div>`;

  const form   = container.querySelector('#login-form');
  const errBox = container.querySelector('#login-error');
  const btn    = container.querySelector('#login-btn');

  form.addEventListener('submit', async e => {
    e.preventDefault();
    errBox.classList.remove('show');
    let valid = true;
    const email = container.querySelector('#login-email');
    const pw    = container.querySelector('#login-pw');
    if (!email.value || !email.value.includes('@')) {
      container.querySelector('#login-email-err').classList.add('show');
      email.classList.add('input-err'); valid = false;
    } else {
      container.querySelector('#login-email-err').classList.remove('show');
      email.classList.remove('input-err');
    }
    if (!pw.value || pw.value.length < 8) {
      container.querySelector('#login-pw-err').classList.add('show');
      pw.classList.add('input-err'); valid = false;
    } else {
      container.querySelector('#login-pw-err').classList.remove('show');
      pw.classList.remove('input-err');
    }
    if (!valid) return;
    btn.disabled  = true;
    btn.innerHTML = '<span class="spin-sm"></span> Signing in…';
    const { ok, data } = await auth.login(email.value.trim(), pw.value);
    if (ok) { navigate('explore'); }
    else {
      const msg = data?.detail || data?.error?.message || 'Invalid credentials.';
      errBox.textContent = msg; errBox.classList.add('show');
      btn.disabled = false; btn.textContent = 'Sign In';
    }
  });

  container.querySelector('#to-register').addEventListener('click', () => navigate('register'));
}

export function renderRegister(container) {
  container.innerHTML = `
    <div class="auth-page animate-fade">
      <button class="auth-back-btn" id="reg-back">←</button>
      <h1 class="auth-title">Create account</h1>
      <p class="auth-tagline">Join the hunt in Lavapiés</p>
      <div class="auth-error" id="reg-error"></div>
      <form class="auth-form" id="reg-form" novalidate>
        <div class="input-wrap">
          <label for="reg-email">Email</label>
          <input class="input" id="reg-email" type="email" autocomplete="email"
                 placeholder="you@example.com" required>
        </div>
        <div class="input-wrap">
          <label for="reg-username">Username</label>
          <input class="input" id="reg-username" type="text" autocomplete="username"
                 placeholder="explorer42" required minlength="3">
          <div class="field-error" id="reg-username-err">At least 3 characters</div>
        </div>
        <div class="input-wrap">
          <label for="reg-pw">Password</label>
          <input class="input" id="reg-pw" type="password" autocomplete="new-password"
                 placeholder="Min 8 characters" required minlength="8">
        </div>
        <div class="input-wrap">
          <label for="reg-pw2">Confirm password</label>
          <input class="input" id="reg-pw2" type="password" autocomplete="new-password"
                 placeholder="Repeat password" required>
          <div class="field-error" id="reg-pw2-err">Passwords do not match</div>
        </div>
        <button class="btn btn-primary" type="submit" id="reg-btn">Create Account</button>
      </form>
      <p style="font-size:11px;color:var(--text-3);text-align:center;margin-top:14px;line-height:1.5">
        By creating an account you agree to our Terms of Service and Privacy Policy.
      </p>
      <p class="auth-link">Already have an account?
        <span id="to-login" style="cursor:pointer;color:var(--primary);font-weight:700">Sign in</span>
      </p>
    </div>`;

  const form   = container.querySelector('#reg-form');
  const errBox = container.querySelector('#reg-error');
  const btn    = container.querySelector('#reg-btn');

  form.addEventListener('submit', async e => {
    e.preventDefault();
    errBox.classList.remove('show');
    let valid = true;
    const email    = container.querySelector('#reg-email').value.trim();
    const username = container.querySelector('#reg-username').value.trim();
    const pw       = container.querySelector('#reg-pw').value;
    const pw2      = container.querySelector('#reg-pw2').value;
    if (username.length < 3) {
      container.querySelector('#reg-username-err').classList.add('show'); valid = false;
    } else { container.querySelector('#reg-username-err').classList.remove('show'); }
    if (pw !== pw2) {
      container.querySelector('#reg-pw2-err').classList.add('show'); valid = false;
    } else { container.querySelector('#reg-pw2-err').classList.remove('show'); }
    if (!valid || !email || pw.length < 8) return;
    btn.disabled  = true;
    btn.innerHTML = '<span class="spin-sm"></span> Creating account…';
    const { ok, data } = await auth.register(email, username, pw, pw2);
    if (ok) {
      const loginRes = await auth.login(email, pw);
      if (loginRes.ok) { navigate('explore'); return; }
    }
    const msg = data?.email?.[0] || data?.username?.[0] || data?.detail || 'Registration failed.';
    errBox.textContent = msg; errBox.classList.add('show');
    btn.disabled = false; btn.textContent = 'Create Account';
  });

  container.querySelector('#reg-back').addEventListener('click', () => navigate('login'));
  container.querySelector('#to-login').addEventListener('click', () => navigate('login'));
}
