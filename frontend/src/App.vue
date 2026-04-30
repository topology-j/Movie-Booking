<template>
  <div id="app-root">
    <nav class="navbar">
      <RouterLink to="/" class="brand">🎬 CinemaPlus</RouterLink>
      <div class="nav-links">
        <RouterLink to="/">영화</RouterLink>
        <RouterLink to="/activities">액티비티</RouterLink>
        <RouterLink to="/concession">매점</RouterLink>
        <template v-if="auth.isLoggedIn">
          <RouterLink v-if="auth.isAdmin" to="/admin">관리</RouterLink>
          <RouterLink to="/payment">결제하기</RouterLink>
          <RouterLink to="/mypage">마이페이지</RouterLink>
          <span class="point-badge">{{ auth.pointBalance.toLocaleString() }}P</span>
          <button class="logout-btn" @click="auth.logout(); $router.push('/')">로그아웃</button>
        </template>
        <template v-else>
          <RouterLink to="/login" class="login-btn">로그인</RouterLink>
        </template>
      </div>
    </nav>
    <main class="main-content">
      <RouterView />
    </main>
  </div>
</template>

<script setup>
import { RouterLink, RouterView } from "vue-router";
import { useAuthStore } from "@/stores/auth";
const auth = useAuthStore();
</script>

<style>
* { box-sizing: border-box; margin: 0; padding: 0; }
body { background: #0d0d14; color: #e8e8f0; font-family: "Segoe UI", sans-serif; min-height: 100vh; }
a { text-decoration: none; color: inherit; }

.navbar {
  position: sticky; top: 0; z-index: 100;
  display: flex; align-items: center; justify-content: space-between;
  padding: 0 32px; height: 60px;
  background: #12121f; border-bottom: 1px solid #2a2a4a;
}
.brand { font-size: 1.2rem; font-weight: 700; color: #e0a820; }
.nav-links { display: flex; align-items: center; gap: 20px; font-size: 0.9rem; }
.nav-links a { color: #aaa; transition: color .2s; }
.nav-links a:hover, .nav-links a.router-link-active { color: #e8e8f0; }
.point-badge { font-size: 0.8rem; background: #1e2a3e; color: #5599ff; padding: 3px 10px; border-radius: 12px; }
.login-btn { background: #e0a820; color: #000 !important; padding: 6px 16px; border-radius: 6px; font-weight: 600; }
.logout-btn { background: none; border: 1px solid #444; color: #aaa; padding: 5px 12px; border-radius: 6px; cursor: pointer; font-size: 0.85rem; }
.logout-btn:hover { border-color: #666; color: #e8e8f0; }
.main-content { max-width: 1200px; margin: 0 auto; padding: 32px 24px; }
</style>
