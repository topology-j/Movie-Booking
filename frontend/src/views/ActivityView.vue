<template>
  <div>
    <h2 class="page-title">액티비티</h2>

    <div class="act-grid">
      <div v-for="a in activities" :key="a.activity_id"
        :class="['act-card', { selected: selActivity?.activity_id === a.activity_id }]"
        @click="selectActivity(a)">
        <img class="act-img" :src="a.image_url || '/activity-default.svg'" :alt="a.name" />
        <div class="act-type-tag">{{ a.type }}</div>
        <div class="act-name">{{ a.name }}</div>
        <div class="act-desc">{{ a.description }}</div>
        <div class="act-footer">
          <span class="act-duration" v-if="a.duration">{{ a.duration }}분</span>
          <span class="act-price">{{ fmt(a.base_price) }}원/인</span>
        </div>
      </div>
    </div>

    <!-- 슬롯 선택 -->
    <transition name="slide">
      <div v-if="selActivity" class="slot-section">
        <h3>시간대 선택 — {{ selActivity.name }}</h3>
        <div class="date-row">
          <button v-for="d in dates" :key="d" :class="['date-btn', { active: selDate===d }]" @click="selDate=d; loadSlots()">
            {{ fmtDate(d) }}
          </button>
        </div>

        <div v-if="slots.length===0" class="empty">선택한 날짜에 예약 가능한 시간대가 없습니다.</div>
        <div class="slot-grid">
          <div v-for="sl in slots" :key="sl.slot_id"
            :class="['slot-card', { selected: selSlot?.slot_id===sl.slot_id, full: isFull(sl) }]"
            @click="!isFull(sl) && selectSlot(sl)">
            <div class="slot-time">{{ sl.start_time }} ~ {{ sl.end_time }}</div>
            <div class="slot-cap" :class="{ full: isFull(sl) }">
              {{ isFull(sl) ? '마감' : `잔여 ${sl.max_capacity - sl.reserved_count}명` }}
            </div>
          </div>
        </div>

        <!-- 결제 폼 -->
        <transition name="slide">
          <div v-if="selSlot" class="pay-panel">
            <h4>결제 정보</h4>
            <div class="pay-row people-row"><label>인원 선택</label>
              <div class="people-control">
                <div class="people-stepper">
                  <button type="button" class="step-btn" :disabled="peopleCount <= 1" @click="changePeople(-1)">−</button>
                  <strong>{{ peopleCount }}명</strong>
                  <button type="button" class="step-btn" :disabled="peopleCount >= remainingCapacity" @click="changePeople(1)">+</button>
                </div>
                <div class="people-picker">
                  <button
                    v-for="n in participantOptions"
                    :key="n"
                    type="button"
                    :class="['person-chip', { selected: peopleCount === n }]"
                    @click="selectPeopleCount(n)"
                  >
                    {{ n }}명
                  </button>
                </div>
                <span class="people-count">잔여 {{ remainingCapacity }}명</span>
              </div>
            </div>
            <div class="pay-row"><label>단가</label><span>{{ fmt(selActivity.base_price) }}원/인</span></div>
            <div class="pay-row"><label>원가</label><span class="amount">{{ fmt(selActivity.base_price * peopleCount) }}원</span></div>
            <div class="pay-row">
              <label>쿠폰</label>
              <select v-model="selCouponId" class="sel">
                <option :value="null">쿠폰 없음</option>
                <option v-for="uc in actCoupons" :key="uc.user_coupon_id" :value="uc.user_coupon_id">
                  {{ uc.name }} ({{ uc.discount_method==='RATE' ? uc.discount_value+'%' : fmt(uc.discount_value)+'원' }} 할인)
                </option>
              </select>
            </div>
            <div class="pay-row" v-if="couponDiscount>0"><label>쿠폰 할인</label><span class="disc">-{{ fmt(couponDiscount) }}원</span></div>
            <div class="pay-row">
              <label>포인트</label>
              <div class="point-row">
                <input v-model.number="usePoint" type="number" min="0" :max="auth.pointBalance" class="inp" style="width:90px" />
                <span class="point-hint">보유 {{ fmt(auth.pointBalance) }}P</span>
              </div>
            </div>
            <div class="pay-row final"><label>최종 금액</label><span class="final-amt">{{ fmt(finalAmount) }}원</span></div>
            <div class="method-row">
              <button v-for="m in methods" :key="m.v" :class="['method-btn', { active: payMethod===m.v }]" @click="payMethod=m.v">{{ m.label }}</button>
            </div>
            <button class="pay-btn" :disabled="paying" @click="doBook">
              {{ paying ? '처리 중...' : `${fmt(finalAmount)}원 바로 결제` }}
            </button>
            <button class="cart-btn" :disabled="paying" @click="addToCart">
              🛒 결제 페이지에 담기
            </button>
          </div>
        </transition>
      </div>
    </transition>

    <!-- 완료 -->
    <div v-if="result" class="overlay" @click.self="result=null">
      <div class="result-box">
        <div class="result-icon">✓</div>
        <h3>예약 완료!</h3>
        <p>{{ selActivity?.name }}</p>
        <p>{{ selDate }} {{ selSlot?.start_time }}</p>
        <p>{{ peopleCount }}명 · {{ fmt(result.final_amount) }}원</p>
        <p v-if="result.earn_point>0" class="earn">+{{ result.earn_point }}P 적립</p>
        <button class="go-btn" @click="$router.push('/mypage')">마이페이지로</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue";
import { useRouter } from "vue-router";
import { useAuthStore } from "@/stores/auth";
import api from "@/api";

const router = useRouter();
const auth   = useAuthStore();

const activities  = ref([]);
const slots       = ref([]);
const coupons     = ref([]);
const selActivity = ref(null);
const selSlot     = ref(null);
const selDate     = ref("");
const selCouponId = ref(null);
const peopleCount = ref(1);
const usePoint    = ref(0);
const payMethod   = ref("CARD");
const paying      = ref(false);
const result      = ref(null);

const methods = [
  { v: "CARD", label: "카드" },
  { v: "KAKAO_PAY", label: "카카오페이" },
  { v: "NAVER_PAY", label: "네이버페이" },
];

const dates = (() => {
  const d = [];
  for (let i = 0; i < 5; i++) {
    const dt = new Date(); dt.setDate(dt.getDate() + i);
    d.push(dt.toISOString().slice(0,10));
  }
  return d;
})();

selDate.value = dates[0];

const fmt = v => Number(v||0).toLocaleString("ko-KR");
const fmtDate = d => { const dt = new Date(d); const days=["일","월","화","수","목","금","토"]; return `${dt.getMonth()+1}/${dt.getDate()}(${days[dt.getDay()]})`; };
const isFull = sl => sl.reserved_count >= sl.max_capacity;

const actCoupons = computed(() => coupons.value.filter(c => ["ACTIVITY","ALL"].includes(c.target_type) && c.status==="AVAILABLE"));
const remainingCapacity = computed(() => selSlot.value ? Math.max(0, selSlot.value.max_capacity - selSlot.value.reserved_count) : 0);
const participantOptions = computed(() => Array.from({ length: remainingCapacity.value }, (_, i) => i + 1));
const original   = computed(() => selActivity.value ? selActivity.value.base_price * peopleCount.value : 0);
const couponDiscount = computed(() => {
  if (!selCouponId.value) return 0;
  const uc = coupons.value.find(c => c.user_coupon_id === selCouponId.value);
  if (!uc) return 0;
  if (uc.discount_method === "RATE") return Math.min(Math.floor(original.value * uc.discount_value / 100), uc.max_discount_amount || 999999);
  return uc.discount_value;
});
const finalAmount = computed(() => Math.max(0, original.value - couponDiscount.value - Math.min(usePoint.value, auth.pointBalance)));

function selectActivity(a) {
  selActivity.value = a; selSlot.value = null;
  peopleCount.value = 1;
  loadSlots();
}

function selectSlot(sl) {
  selSlot.value = sl;
  peopleCount.value = 1;
  selCouponId.value = null;
  usePoint.value = 0;
}

function selectPeopleCount(n) {
  peopleCount.value = Math.min(Math.max(1, n), remainingCapacity.value || 1);
}

function changePeople(delta) {
  selectPeopleCount(peopleCount.value + delta);
}

async function loadSlots() {
  if (!selActivity.value) return;
  slots.value = await api.getActivitySlots(selActivity.value.activity_id, selDate.value);
}

async function doBook() {
  if (paying.value) return;
  paying.value = true;
  try {
    const reservation = await api.createActivityReservation({
      ...auth.orderIdentity,
      activity_id:  selActivity.value.activity_id,
      slot_id:      selSlot.value.slot_id,
      people_count: peopleCount.value,
    });
    router.push({ path: "/payment", query: { type: "ACTIVITY", id: reservation.activity_reservation_id } });
  } catch (e) { alert(e.message); }
  finally { paying.value = false; }
}

async function addToCart() {
  if (paying.value) return;
  paying.value = true;
  try {
    await api.createActivityReservation({
      ...auth.orderIdentity,
      activity_id:  selActivity.value.activity_id,
      slot_id:      selSlot.value.slot_id,
      people_count: peopleCount.value,
    });
    router.push("/payment");
  } catch (e) { alert(e.message); }
  finally { paying.value = false; }
}

onMounted(async () => {
  activities.value = await api.getActivities();
  if (auth.isLoggedIn) coupons.value = await api.getUserCoupons(auth.userId);
});
</script>

<style scoped>
.page-title { font-size: 1.3rem; margin-bottom: 24px; }
.act-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px,1fr)); gap: 16px; margin-bottom: 32px; }
.act-card { background: #14142a; border: 1px solid #2a2a4a; border-radius: 12px; padding: 0 0 18px; cursor: pointer; transition: all .2s; overflow: hidden; }
.act-card:hover    { border-color: #5555cc; }
.act-card.selected { border-color: #e0a820; background: #1a1a35; }
.act-img { width: 100%; aspect-ratio: 16 / 9; object-fit: cover; display: block; background: #1a1a2e; }
.act-type-tag { display: inline-block; background: #1e2a3e; color: #5599ff; font-size: 0.72rem; padding: 2px 8px; border-radius: 10px; margin: 14px 16px 8px; }
.act-name  { font-weight: 600; font-size: 1rem; margin: 0 16px 6px; }
.act-desc  { font-size: 0.82rem; color: #888; margin: 0 16px 12px; }
.act-footer { display: flex; justify-content: space-between; align-items: center; margin: 0 16px; }
.act-duration { font-size: 0.8rem; color: #666; }
.act-price { color: #e0a820; font-weight: 600; }

.slot-section { background: #12121f; border: 1px solid #2a2a4a; border-radius: 12px; padding: 24px; margin-bottom: 24px; }
.slot-section h3 { font-size: 1rem; margin-bottom: 16px; }
.date-row { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 16px; }
.date-btn { background: #1a1a2e; border: 1px solid #2a2a4a; color: #888; padding: 6px 12px; border-radius: 8px; cursor: pointer; font-size: 0.82rem; }
.date-btn.active { background: #e0a820; border-color: #e0a820; color: #000; font-weight: 600; }
.slot-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(140px,1fr)); gap: 10px; margin-bottom: 20px; }
.slot-card { background: #1a1a2e; border: 1px solid #2a2a4a; border-radius: 8px; padding: 12px; cursor: pointer; transition: all .2s; text-align: center; }
.slot-card:hover:not(.full)    { border-color: #e0a820; }
.slot-card.selected { background: #1e2a1e; border-color: #4caf85; }
.slot-card.full     { opacity: .4; cursor: default; }
.slot-time { font-size: 0.9rem; font-weight: 600; margin-bottom: 4px; }
.slot-cap  { font-size: 0.78rem; color: #5599ff; }
.slot-cap.full { color: #cc4444; }

.pay-panel { background: #14142a; border: 1px solid #2a2a4a; border-radius: 10px; padding: 20px; margin-top: 16px; }
.pay-panel h4 { margin-bottom: 14px; font-size: 0.95rem; }
.pay-row { display: flex; align-items: center; justify-content: space-between; padding: 9px 0; border-bottom: 1px solid #1e1e35; gap: 10px; }
.pay-row label { color: #888; font-size: 0.88rem; min-width: 80px; }
.people-row { align-items: flex-start; }
.people-control { display: flex; flex-direction: column; align-items: flex-end; gap: 10px; flex: 1; }
.people-stepper { display: grid; grid-template-columns: 34px minmax(54px, auto) 34px; align-items: center; gap: 8px; }
.people-stepper strong { text-align: center; color: #e8e8f0; font-size: 1rem; }
.step-btn { width: 34px; height: 34px; background: #1e1e35; border: 1px solid #3a3a5a; border-radius: 8px; color: #e8e8f0; cursor: pointer; font-size: 1.1rem; font-weight: 700; line-height: 1; }
.step-btn:hover:not(:disabled) { border-color: #e0a820; color: #e0a820; }
.step-btn:disabled { opacity: .35; cursor: default; }
.people-picker { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 8px; }
.person-chip { min-width: 48px; height: 32px; background: #1e1e35; border: 1px solid #3a3a5a; border-radius: 8px; color: #aaa; cursor: pointer; font-size: 0.82rem; font-weight: 600; transition: all .2s; }
.person-chip:hover { border-color: #e0a820; color: #e8e8f0; }
.person-chip.selected { background: #e0a820; border-color: #e0a820; color: #000; }
.people-count { color: #5599ff; font-size: 0.78rem; text-align: right; }
.pay-row.final { border-top: 1px solid #333; border-bottom: none; margin-top: 6px; }
.pay-row.final label { font-weight: 600; color: #e8e8f0; }
.inp { background: #1e1e35; border: 1px solid #3a3a5a; color: #e8e8f0; border-radius: 6px; padding: 5px 8px; font-size: 0.9rem; width: 60px; text-align: right; }
.sel { background: #1e1e35; border: 1px solid #3a3a5a; color: #e8e8f0; border-radius: 6px; padding: 5px 8px; font-size: 0.82rem; }
.amount    { color: #e0a820; font-weight: 600; }
.disc      { color: #cc6666; }
.final-amt { color: #4caf85; font-size: 1.1rem; font-weight: 700; }
.point-row { display: flex; align-items: center; gap: 8px; }
.point-hint { font-size: 0.75rem; color: #5599ff; }
.method-row { display: flex; gap: 8px; margin: 12px 0; }
.method-btn { background: #1a1a2e; border: 1px solid #2a2a4a; color: #888; padding: 7px 14px; border-radius: 7px; cursor: pointer; font-size: 0.82rem; }
.method-btn.active { background: #1e2a3e; border-color: #5599ff; color: #5599ff; }
.pay-btn { width: 100%; padding: 12px; background: linear-gradient(135deg,#e0a820,#c48b00); border: none; border-radius: 8px; color: #000; font-weight: 700; cursor: pointer; }
.pay-btn:disabled { opacity: .5; cursor: default; }
.cart-btn { width: 100%; padding: 10px; margin-top: 8px; background: none; border: 1px solid #5599ff; border-radius: 8px; color: #5599ff; font-weight: 600; font-size: 0.88rem; cursor: pointer; }
.cart-btn:hover:not(:disabled) { background: #1e2a3e; }
.cart-btn:disabled { opacity: .5; cursor: default; }

.empty { color: #555; text-align: center; padding: 20px; }
.overlay { position: fixed; inset: 0; background: rgba(0,0,0,.7); display: flex; align-items: center; justify-content: center; z-index: 999; }
.result-box { background: #14142a; border: 1px solid #2a2a4a; border-radius: 16px; padding: 36px; text-align: center; width: 320px; }
.result-icon { font-size: 2.5rem; color: #4caf85; margin-bottom: 10px; }
.result-box h3 { margin-bottom: 14px; }
.result-box p { color: #aaa; margin-bottom: 6px; font-size: 0.9rem; }
.earn { color: #5599ff !important; font-weight: 600; }
.go-btn { display: block; width: 100%; padding: 11px; margin-top: 14px; background: #e0a820; border: none; border-radius: 8px; color: #000; font-weight: 600; cursor: pointer; }

.slide-enter-active, .slide-leave-active { transition: all .25s ease; }
.slide-enter-from, .slide-leave-to { opacity: 0; transform: translateY(-10px); }
</style>
