<template>
  <div class="login-wrap">
    <div class="login-box">
      <h1>🎬 CinemaPlus</h1>
      <div class="tab-row">
        <button :class="{ active: mode === 'login' }"    @click="mode='login'">로그인</button>
        <button :class="{ active: mode === 'register' }" @click="mode='register'">회원가입</button>
        <button :class="{ active: mode === 'guest' }"    @click="mode='guest'">비회원</button>
      </div>

      <!-- 로그인 -->
      <form v-if="mode==='login'" @submit.prevent="handleLogin">
        <div class="field"><label>아이디</label><input v-model="form.login_id" placeholder="이름 또는 이메일" required /></div>
        <div class="field"><label>비밀번호</label><input v-model="form.password" type="password" placeholder="비밀번호" required /></div>
        <div class="quick-row">
          <button type="button" @click="fillUser">사용자 계정 입력</button>
          <button type="button" @click="fillAdmin">관리자 계정 입력</button>
        </div>
        <button type="submit" class="submit-btn" :disabled="loading">{{ loading ? '로그인 중...' : '로그인' }}</button>
        <p class="hint">사용자: hong@cinema.com / user1234</p>
        <p class="hint">관리자: admin@cinema.com / admin1234</p>
      </form>

      <!-- 회원가입 -->
      <form v-else-if="mode==='register'" @submit.prevent="handleRegister">
        <div class="field"><label>이름</label><input v-model="form.name" placeholder="홍길동" required /></div>
        <div class="field"><label>이메일</label><input v-model="form.email" type="email" placeholder="이메일" required /></div>
        <div class="field"><label>비밀번호</label><input v-model="form.password" type="password" placeholder="비밀번호" required /></div>
        <div class="field"><label>전화번호</label><input v-model="form.phone" placeholder="010-0000-0000" /></div>
        <button type="submit" class="submit-btn" :disabled="loading">{{ loading ? '처리 중...' : '회원가입' }}</button>
      </form>

      <!-- 비회원 예매 -->
      <form v-else @submit.prevent="handleGuest">
        <p class="guest-desc">로그인 없이 예매하실 수 있습니다.<br>이름·전화번호·이메일로 예매 내역을 확인하세요.</p>
        <div class="field"><label>이름</label><input v-model="form.name" placeholder="홍길동" required /></div>
        <div class="field"><label>전화번호</label><input v-model="form.phone" placeholder="010-0000-0000" required /></div>
        <div class="field"><label>이메일</label><input v-model="form.email" type="email" placeholder="example@email.com" required /></div>
        <button type="submit" class="submit-btn guest-btn" :disabled="loading">{{ loading ? '처리 중...' : '비회원으로 계속' }}</button>
      </form>

      <p v-if="error" class="error">{{ error }}</p>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from "vue";
import { useRouter } from "vue-router";
import { useAuthStore } from "@/stores/auth";
import api from "@/api";

const router  = useRouter();
const auth    = useAuthStore();
const mode    = ref("login");
const loading = ref(false);
const error   = ref("");
const form    = reactive({ login_id: "", password: "", name: "", email: "", phone: "" });

async function handleLogin() {
  loading.value = true; error.value = "";
  try {
    const user = await api.login({ login_id: form.login_id.trim(), password: form.password.trim() });
    auth.setUser(user);
    router.push("/");
  } catch (e) { error.value = e.message; }
  finally { loading.value = false; }
}

async function handleRegister() {
  loading.value = true; error.value = "";
  try {
    await api.register({ name: form.name, email: form.email, password: form.password, phone: form.phone });
    mode.value = "login";
    error.value = "";
    alert("회원가입 완료! 로그인해 주세요.");
  } catch (e) { error.value = e.message; }
  finally { loading.value = false; }
}

async function handleGuest() {
  if (!form.name.trim() || !form.phone.trim() || !form.email.trim()) {
    error.value = "이름, 전화번호, 이메일을 모두 입력해 주세요.";
    return;
  }
  loading.value = true; error.value = "";
  try {
    const user = await api.guestLogin({ name: form.name.trim(), phone: form.phone.trim(), email: form.email.trim() });
    auth.setUser(user);
    router.push("/");
  } catch (e) { error.value = e.message; }
  finally { loading.value = false; }
}

function fillUser()  { form.login_id = "hong@cinema.com";  form.password = "user1234"; }
function fillAdmin() { form.login_id = "admin@cinema.com"; form.password = "admin1234"; }
</script>

<style scoped>
.login-wrap { display: flex; justify-content: center; align-items: center; min-height: 80vh; }
.login-box { background: #14142a; border: 1px solid #2a2a4a; border-radius: 16px; padding: 40px; width: 400px; }
h1 { text-align: center; color: #e0a820; margin-bottom: 28px; font-size: 1.5rem; }
.tab-row { display: flex; gap: 0; margin-bottom: 28px; border-radius: 8px; overflow: hidden; border: 1px solid #2a2a4a; }
.tab-row button { flex: 1; padding: 10px; background: #1a1a2e; border: none; color: #888; cursor: pointer; font-size: 0.9rem; transition: all .2s; }
.tab-row button.active { background: #e0a820; color: #000; font-weight: 600; }
.field { margin-bottom: 16px; }
.field label { display: block; font-size: 0.85rem; color: #888; margin-bottom: 6px; }
.field input { width: 100%; background: #1e1e35; border: 1px solid #3a3a5a; color: #e8e8f0; border-radius: 8px; padding: 10px 14px; font-size: 0.95rem; box-sizing: border-box; }
.field input:focus { outline: none; border-color: #e0a820; }
.submit-btn { width: 100%; padding: 12px; background: linear-gradient(135deg,#e0a820,#c48b00); border: none; border-radius: 8px; color: #000; font-weight: 700; font-size: 1rem; cursor: pointer; margin-top: 8px; }
.submit-btn:disabled { opacity: .6; cursor: default; }
.guest-btn { background: linear-gradient(135deg,#4caf85,#2e8b57); color: #fff; }
.guest-desc { color: #888; font-size: 0.85rem; line-height: 1.6; margin-bottom: 20px; text-align: center; }
.quick-row { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin: 4px 0 10px; }
.quick-row button { background: #1e2a3e; border: 1px solid #3a4a6a; color: #9fc4ff; border-radius: 8px; padding: 8px; cursor: pointer; font-size: 0.82rem; }
.quick-row button:hover { border-color: #5599ff; }
.hint  { text-align: center; font-size: 0.78rem; color: #555; margin-top: 12px; }
.error { color: #cc6666; font-size: 0.85rem; margin-top: 12px; text-align: center; }
</style>
