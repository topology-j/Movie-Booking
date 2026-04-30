<template>
  <div class="reserve-wrap">
    <h2 class="page-title">좌석 선택 · 결제</h2>

    <div v-if="loading" class="state-msg">불러오는 중...</div>
    <div v-else-if="!screening" class="state-msg">상영 정보를 찾을 수 없습니다.</div>
    <template v-else>
      <!-- 상영 정보 -->
      <div class="info-bar">
        <span class="movie-title-tag">{{ screening.movie_id }}번 영화</span>
        <span>{{ screening.screening_date }} {{ screening.start_time }}~{{ screening.end_time }}</span>
        <span>기본 {{ screening.price?.toLocaleString() }}원/석</span>
      </div>

      <!-- 좌석 맵 -->
      <div class="screen-label">SCREEN</div>
      <div class="seat-map">
        <div v-for="row in seatRows" :key="row" class="seat-row">
          <span class="row-label">{{ row }}</span>
          <div class="seats">
            <div
              v-for="s in seatsByRow[row]" :key="s.seat_id"
              :class="['seat', s.seat_type === '커플' ? 'couple' : '', { reserved: s.is_reserved, selected: selectedIds.has(s.seat_id) }]"
              @click="toggleSeat(s)"
            >{{ s.seat_number }}</div>
          </div>
        </div>
      </div>
      <div class="legend">
        <span class="dot normal"></span> 일반
        <span class="dot couple-dot"></span> 커플
        <span class="dot reserved-dot"></span> 예매됨
        <span class="dot selected-dot"></span> 선택
      </div>

      <!-- 결제 패널 -->
      <div class="pay-panel">
        <h3>결제 정보</h3>
        <div class="pay-row"><label>선택 좌석</label>
          <span>{{ selectedSeats.map(s => s.row_name+s.seat_number).join(', ') || '없음' }}</span>
        </div>
        <div class="pay-row"><label>좌석 수</label><span>{{ selectedSeats.length }}석</span></div>
        <div class="pay-row"><label>원가</label><span>{{ fmt(originalAmount) }}원</span></div>

        <!-- 쿠폰 -->
        <div class="pay-row">
          <label>쿠폰</label>
          <select v-model="selCouponId" class="sel">
            <option :value="null">쿠폰 없음</option>
            <option v-for="uc in movieCoupons" :key="uc.user_coupon_id" :value="uc.user_coupon_id">
              {{ uc.name }} ({{ uc.discount_method==='RATE' ? uc.discount_value+'%' : uc.discount_value.toLocaleString()+'원' }} 할인)
            </option>
          </select>
        </div>
        <div class="pay-row" v-if="couponDiscount>0"><label>쿠폰 할인</label><span class="disc">-{{ fmt(couponDiscount) }}원</span></div>

        <!-- 멤버십 할인 -->
        <div class="pay-row" v-if="auth.user?.discount_rate">
          <label>멤버십 할인</label><span class="disc">-{{ fmt(membershipDiscount) }}원 ({{ auth.user.discount_rate }}%)</span>
        </div>

        <!-- 포인트 -->
        <div class="pay-row">
          <label>포인트 사용</label>
          <div class="point-row">
            <input v-model.number="usePoint" type="number" min="0" :max="auth.pointBalance" class="point-inp" />
            <span class="point-hint">보유 {{ fmt(auth.pointBalance) }}P</span>
          </div>
        </div>

        <div class="pay-row final"><label>최종 결제 금액</label><span class="final-amt">{{ fmt(finalAmount) }}원</span></div>

        <!-- 결제 수단 -->
        <div class="method-row">
          <button v-for="m in methods" :key="m.v" :class="['method-btn', { active: payMethod===m.v }]" @click="payMethod=m.v">{{ m.label }}</button>
        </div>

        <button class="pay-btn" :disabled="selectedSeats.length===0 || paying" @click="doReserve">
          {{ paying ? '결제 중...' : `${fmt(finalAmount)}원 바로 결제` }}
        </button>
        <button class="cart-btn" :disabled="selectedSeats.length===0 || paying" @click="addToCart">
          🛒 결제 페이지에 담기
        </button>
      </div>
    </template>

    <!-- 완료 팝업 -->
    <div v-if="result" class="overlay" @click.self="$router.push('/mypage')">
      <div class="result-box">
        <div class="result-icon">✓</div>
        <h3>예매 완료!</h3>
        <p>예매번호: #{{ result.reservation_id }}</p>
        <p>결제금액: {{ fmt(result.final_amount) }}원</p>
        <p v-if="result.earn_point>0" class="earn">+{{ result.earn_point }}P 적립</p>
        <button class="go-btn" @click="$router.push('/mypage')">마이페이지로</button>
        <button class="go-btn outline" @click="$router.push('/')">홈으로</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useAuthStore } from "@/stores/auth";
import api from "@/api";

const route  = useRoute();
const router = useRouter();
const auth   = useAuthStore();

const screening   = ref(null);
const allSeats    = ref([]);
const loading     = ref(false);
const paying      = ref(false);
const result      = ref(null);
const selectedIds = ref(new Set());
const selCouponId = ref(null);
const usePoint    = ref(0);
const payMethod   = ref("CARD");
const coupons     = ref([]);

const methods = [
  { v: "CARD",      label: "카드" },
  { v: "KAKAO_PAY", label: "카카오페이" },
  { v: "NAVER_PAY", label: "네이버페이" },
];

const fmt = v => Number(v||0).toLocaleString("ko-KR");

const seatRows   = computed(() => [...new Set(allSeats.value.map(s => s.row_name))].sort());
const seatsByRow = computed(() => {
  const m = {};
  seatRows.value.forEach(r => m[r] = allSeats.value.filter(s => s.row_name === r).sort((a,b) => a.seat_number-b.seat_number));
  return m;
});
const selectedSeats = computed(() => allSeats.value.filter(s => selectedIds.value.has(s.seat_id)));
const originalAmount = computed(() => (screening.value?.price || 0) * selectedSeats.value.length);
const membershipDiscount = computed(() => auth.user?.discount_rate ? Math.floor(originalAmount.value * auth.user.discount_rate / 100) : 0);
const movieCoupons = computed(() => coupons.value.filter(c => ["MOVIE","ALL"].includes(c.target_type) && c.status === "AVAILABLE"));
const couponDiscount = computed(() => {
  if (!selCouponId.value) return 0;
  const uc = coupons.value.find(c => c.user_coupon_id === selCouponId.value);
  if (!uc) return 0;
  const base = originalAmount.value - membershipDiscount.value;
  if (uc.discount_method === "RATE") return Math.min(Math.floor(base * uc.discount_value / 100), uc.max_discount_amount || 999999);
  return uc.discount_value;
});
const afterDiscount = computed(() => Math.max(0, originalAmount.value - membershipDiscount.value - couponDiscount.value));
const finalAmount   = computed(() => Math.max(0, afterDiscount.value - Math.min(usePoint.value, auth.pointBalance, afterDiscount.value)));

function toggleSeat(s) {
  if (s.is_reserved) return;
  const ids = new Set(selectedIds.value);
  ids.has(s.seat_id) ? ids.delete(s.seat_id) : ids.add(s.seat_id);
  selectedIds.value = ids;
}

function reservationIdentity() {
  const userId = auth.user?.user_id || auth.userId;
  return userId
    ? { user_id: Number(userId), guest_id: null }
    : { user_id: null, guest_id: auth.guestId };
}

async function doReserve() {
  if (paying.value || !selectedSeats.value.length) return;
  paying.value = true;
  try {
    await api.createReservation({
      ...reservationIdentity(),
      screening_id: Number(route.params.screeningId),
      seat_ids:     [...selectedIds.value],
    });
    router.push("/payment");
  } catch (e) { alert(e.message); }
  finally { paying.value = false; }
}

async function addToCart() {
  if (paying.value || !selectedSeats.value.length) return;
  paying.value = true;
  try {
    await api.createReservation({
      ...reservationIdentity(),
      screening_id: Number(route.params.screeningId),
      seat_ids:     [...selectedIds.value],
    });
    router.push("/payment");
  } catch (e) { alert(e.message); }
  finally { paying.value = false; }
}

onMounted(async () => {
  loading.value = true;
  try {
    const data = await api.getSeats(route.params.screeningId);
    screening.value = data.screening;
    allSeats.value  = data.seats;
    if (auth.isLoggedIn) coupons.value = await api.getUserCoupons(auth.userId);
  } finally { loading.value = false; }
});
</script>

<style scoped>
.reserve-wrap { max-width: 800px; margin: 0 auto; }
.page-title { font-size: 1.3rem; margin-bottom: 20px; }
.state-msg { text-align: center; color: #555; padding: 80px; }

.info-bar { display: flex; gap: 16px; background: #14142a; border: 1px solid #2a2a4a; border-radius: 10px; padding: 14px 20px; margin-bottom: 24px; font-size: 0.9rem; color: #aaa; flex-wrap: wrap; }
.movie-title-tag { color: #e0a820; font-weight: 600; }

.screen-label { text-align: center; background: linear-gradient(90deg,transparent,#5599ff,transparent); color: #fff; font-size: 0.75rem; padding: 6px; border-radius: 4px; margin-bottom: 24px; letter-spacing: 4px; }

.seat-map { display: flex; flex-direction: column; gap: 8px; margin-bottom: 16px; }
.seat-row { display: flex; align-items: center; gap: 8px; }
.row-label { width: 20px; text-align: center; color: #555; font-size: 0.8rem; flex-shrink: 0; }
.seats { display: flex; gap: 6px; flex-wrap: wrap; }
.seat { width: 34px; height: 34px; background: #1e2a3e; border: 1px solid #2a3a5a; border-radius: 6px; display: flex; align-items: center; justify-content: center; font-size: 0.75rem; cursor: pointer; transition: all .15s; color: #aaa; }
.seat:hover:not(.reserved) { border-color: #e0a820; color: #e0a820; }
.seat.couple    { background: #2a1e3e; border-color: #4a2a6a; }
.seat.reserved  { background: #1a1a1a; border-color: #333; color: #333; cursor: default; }
.seat.selected  { background: #e0a820; border-color: #e0a820; color: #000; font-weight: 600; }

.legend { display: flex; gap: 16px; font-size: 0.78rem; color: #888; margin-bottom: 28px; flex-wrap: wrap; }
.dot { display: inline-block; width: 14px; height: 14px; border-radius: 3px; margin-right: 4px; vertical-align: middle; }
.normal { background: #1e2a3e; border: 1px solid #2a3a5a; }
.couple-dot { background: #2a1e3e; border: 1px solid #4a2a6a; }
.reserved-dot { background: #1a1a1a; border: 1px solid #333; }
.selected-dot { background: #e0a820; }

.pay-panel { background: #14142a; border: 1px solid #2a2a4a; border-radius: 12px; padding: 24px; }
.pay-panel h3 { margin-bottom: 16px; font-size: 1rem; }
.pay-row { display: flex; align-items: center; justify-content: space-between; padding: 10px 0; border-bottom: 1px solid #1e1e35; gap: 12px; }
.pay-row:last-of-type { border-bottom: none; }
.pay-row label { color: #888; font-size: 0.9rem; min-width: 100px; }
.pay-row.final { border-top: 1px solid #333; padding-top: 14px; margin-top: 4px; }
.pay-row.final label { font-weight: 600; color: #e8e8f0; }
.disc { color: #cc6666; }
.final-amt { color: #4caf85; font-size: 1.2rem; font-weight: 700; }

.sel { background: #1e1e35; border: 1px solid #3a3a5a; color: #e8e8f0; border-radius: 6px; padding: 6px 10px; font-size: 0.85rem; }
.point-row { display: flex; align-items: center; gap: 8px; }
.point-inp { background: #1e1e35; border: 1px solid #3a3a5a; color: #e8e8f0; border-radius: 6px; padding: 6px 10px; width: 100px; text-align: right; }
.point-hint { font-size: 0.78rem; color: #5599ff; }

.method-row { display: flex; gap: 8px; margin: 16px 0; }
.method-btn { background: #1a1a2e; border: 1px solid #2a2a4a; color: #888; padding: 8px 16px; border-radius: 8px; cursor: pointer; font-size: 0.85rem; transition: all .2s; }
.method-btn.active { background: #1e2a3e; border-color: #5599ff; color: #5599ff; }

.pay-btn { width: 100%; padding: 14px; background: linear-gradient(135deg,#e0a820,#c48b00); border: none; border-radius: 8px; color: #000; font-weight: 700; font-size: 1rem; cursor: pointer; }
.pay-btn:disabled { opacity: .5; cursor: default; }
.cart-btn { width: 100%; padding: 11px; margin-top: 8px; background: none; border: 1px solid #5599ff; border-radius: 8px; color: #5599ff; font-weight: 600; font-size: 0.9rem; cursor: pointer; }
.cart-btn:hover:not(:disabled) { background: #1e2a3e; }
.cart-btn:disabled { opacity: .5; cursor: default; }

.overlay { position: fixed; inset: 0; background: rgba(0,0,0,.7); display: flex; align-items: center; justify-content: center; z-index: 999; }
.result-box { background: #14142a; border: 1px solid #2a2a4a; border-radius: 16px; padding: 40px; text-align: center; width: 340px; }
.result-icon { font-size: 3rem; color: #4caf85; margin-bottom: 12px; }
.result-box h3 { font-size: 1.3rem; margin-bottom: 16px; }
.result-box p { color: #aaa; margin-bottom: 6px; }
.earn { color: #5599ff !important; font-weight: 600; }
.go-btn { display: block; width: 100%; padding: 11px; margin-top: 12px; background: #e0a820; border: none; border-radius: 8px; color: #000; font-weight: 600; cursor: pointer; }
.go-btn.outline { background: none; border: 1px solid #444; color: #aaa; }
</style>
