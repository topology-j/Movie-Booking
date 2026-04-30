<template>
  <div>
    <div class="mypage-header">
      <div class="user-avatar">{{ auth.user?.name?.[0] }}</div>
      <div class="user-info">
        <div class="user-name">{{ auth.user?.name }}</div>
        <div class="user-email">{{ auth.user?.email }}</div>
        <div class="grade-badge">{{ auth.user?.grade_name }} 회원</div>
      </div>
      <div class="point-box">
        <div class="point-label">보유 포인트</div>
        <div class="point-value">{{ fmt(auth.pointBalance) }}<span>P</span></div>
      </div>
    </div>

    <!-- 탭 -->
    <div class="tabs">
      <button v-for="t in tabs" :key="t.k" :class="['tab-btn', { active: tab===t.k }]" @click="tab=t.k">{{ t.label }}</button>
    </div>

    <!-- 영화 예매 내역 -->
    <div v-if="tab==='reservation'">
      <div v-if="!reservations.length" class="empty">예매 내역이 없습니다.</div>
      <div v-for="r in reservations" :key="r.reservation_id" class="history-card">
        <div class="hcard-left">
          <img :src="r.poster_url || placeholder" :alt="r.title" class="thumb" />
        </div>
        <div class="hcard-body">
          <div class="hcard-title">{{ r.title }}</div>
          <div class="hcard-meta">{{ r.screening_date }} {{ r.start_time }} · {{ r.cinema_name }} {{ r.theater_name }}</div>
          <div class="hcard-seats">좌석: {{ r.seats }}</div>
          <div class="hcard-amount">{{ fmt(r.final_amount) }}원 · {{ r.method }}</div>
          <span :class="['res-badge', r.status.toLowerCase()]">{{ resLabel(r.status) }}</span>
        </div>
        <button v-if="r.status==='RESERVED'" class="cancel-btn" @click="cancelRes(r)">취소</button>
      </div>
    </div>

    <!-- 액티비티 내역 -->
    <div v-if="tab==='activity'">
      <div v-if="!actReservations.length" class="empty">액티비티 예약 내역이 없습니다.</div>
      <div v-for="r in actReservations" :key="r.activity_reservation_id" class="history-card">
        <div class="hcard-body">
          <div class="hcard-title">{{ r.activity_name }}</div>
          <div class="hcard-meta">{{ r.use_date }} {{ r.start_time }}~{{ r.end_time }}</div>
          <div class="hcard-meta">{{ r.people_count }}명 · {{ r.method }}</div>
          <div class="hcard-amount">{{ fmt(r.final_amount) }}원</div>
          <span :class="['res-badge', r.status.toLowerCase()]">{{ resLabel(r.status) }}</span>
        </div>
        <button v-if="r.status==='RESERVED'" class="cancel-btn" @click="cancelAct(r)">취소</button>
      </div>
    </div>

    <!-- 매점 내역 -->
    <div v-if="tab==='concession'">
      <div v-if="!concessionOrders.length" class="empty">매점 주문 내역이 없습니다.</div>
      <div v-for="o in concessionOrders" :key="o.concession_order_id" class="history-card">
        <div class="hcard-body">
          <div class="hcard-title">주문 #{{ o.concession_order_id }}</div>
          <div class="hcard-meta">{{ o.created_at?.slice(0,16) }} · {{ o.method }}</div>
          <div class="item-list">
            <span v-for="item in o.items" :key="item.product_id" class="order-item">
              {{ item.product_name }} x{{ item.quantity }}
            </span>
          </div>
          <div class="hcard-amount">{{ fmt(o.final_amount) }}원</div>
          <span :class="['res-badge', o.status.toLowerCase()]">{{ orderLabel(o.status) }}</span>
        </div>
        <button v-if="o.status==='ORDERED'" class="cancel-btn" @click="cancelCon(o)">취소</button>
      </div>
    </div>

    <!-- 포인트 내역 -->
    <div v-if="tab==='point'">
      <div class="point-summary">
        현재 보유 <strong>{{ fmt(auth.pointBalance) }}P</strong>
      </div>
      <div v-if="!pointHistory.length" class="empty">포인트 내역이 없습니다.</div>
      <div v-for="p in pointHistory" :key="p.point_id" class="point-row">
        <div>
          <div class="point-desc">{{ p.description }}</div>
          <div class="point-date">{{ p.created_at?.slice(0,16) }}</div>
        </div>
        <span :class="['point-amount', p.type]">{{ p.amount > 0 ? '+' : '' }}{{ fmt(p.amount) }}P</span>
      </div>
    </div>

    <!-- 쿠폰 -->
    <div v-if="tab==='coupon'">
      <div v-if="!coupons.length" class="empty">보유 쿠폰이 없습니다.</div>
      <div v-for="uc in coupons" :key="uc.user_coupon_id" :class="['coupon-card', uc.status.toLowerCase()]">
        <div class="coupon-left">
          <div class="coupon-name">{{ uc.name }}</div>
          <div class="coupon-desc">{{ uc.description }}</div>
          <div class="coupon-target">대상: {{ targetLabel(uc.target_type) }}</div>
          <div class="coupon-expire">~ {{ uc.end_date }}</div>
        </div>
        <div class="coupon-right">
          <div class="coupon-value">
            {{ uc.discount_method==='RATE' ? uc.discount_value+'%' : fmt(uc.discount_value)+'원' }}
          </div>
          <span :class="['coupon-badge', uc.status.toLowerCase()]">{{ couponLabel(uc.status) }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { useAuthStore } from "@/stores/auth";
import api from "@/api";

const auth = useAuthStore();

const tab             = ref("reservation");
const reservations    = ref([]);
const actReservations = ref([]);
const concessionOrders = ref([]);
const pointHistory    = ref([]);
const coupons         = ref([]);
const placeholder     = "https://via.placeholder.com/80x120/1a1a2e/555?text=No";

const tabs = [
  { k: "reservation", label: "영화 예매" },
  { k: "activity",    label: "액티비티" },
  { k: "concession",  label: "매점 주문" },
  { k: "point",       label: "포인트" },
  { k: "coupon",      label: "쿠폰" },
];

const fmt = v => Number(v||0).toLocaleString("ko-KR");
const resLabel    = s => ({ RESERVED:"예매완료", CANCELLED:"취소됨", USED:"사용완료" }[s] || s);
const orderLabel  = s => ({ ORDERED:"주문완료", CANCELLED:"취소됨", PICKED_UP:"수령완료" }[s] || s);
const couponLabel = s => ({ AVAILABLE:"사용가능", USED:"사용됨", EXPIRED:"만료됨" }[s] || s);
const targetLabel = t => ({ MOVIE:"영화", ACTIVITY:"액티비티", CONCESSION:"매점", ALL:"전체" }[t] || t);

function removeAfter(list, key, value) {
  setTimeout(() => {
    list.value = list.value.filter(item => item[key] !== value);
  }, 5000);
}

async function cancelRes(r) {
  if (!confirm(`예매(${r.title})를 취소하시겠습니까?`)) return;
  try {
    await api.cancelReservation(r.reservation_id, { user_id: auth.userId });
    r.status = "CANCELLED";
    removeAfter(reservations, "reservation_id", r.reservation_id);
  } catch (e) { alert(e.message); }
}

async function cancelAct(r) {
  if (!confirm(`액티비티(${r.activity_name})를 취소하시겠습니까?`)) return;
  try {
    await api.cancelActivityReservation(r.activity_reservation_id, { user_id: auth.userId });
    r.status = "CANCELLED";
    removeAfter(actReservations, "activity_reservation_id", r.activity_reservation_id);
  } catch (e) { alert(e.message); }
}

async function cancelCon(o) {
  if (!confirm(`주문 #${o.concession_order_id}을 취소하시겠습니까?`)) return;
  try {
    await api.cancelConcessionOrder(o.concession_order_id, { user_id: auth.userId });
    o.status = "CANCELLED";
    removeAfter(concessionOrders, "concession_order_id", o.concession_order_id);
  } catch (e) { alert(e.message); }
}

async function load() {
  const uid = auth.userId;
  const [res, actRes, conOrders, pts, cps, user] = await Promise.all([
    api.getUserReservations(uid),
    api.getUserActivityReservations(uid),
    api.getUserConcessionOrders(uid),
    api.getUserPoints(uid),
    api.getUserCoupons(uid),
    api.getUser(uid),
  ]);
  reservations.value    = res;
  actReservations.value = actRes;
  concessionOrders.value = conOrders;
  pointHistory.value    = pts.history;
  coupons.value         = cps;
  auth.setUser({ ...auth.user, point_balance: user.point_balance });
}

onMounted(load);
</script>

<style scoped>
.mypage-header { display: flex; align-items: center; gap: 20px; background: #14142a; border: 1px solid #2a2a4a; border-radius: 12px; padding: 24px; margin-bottom: 28px; }
.user-avatar { width: 60px; height: 60px; background: linear-gradient(135deg,#e0a820,#c48b00); border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 1.5rem; font-weight: 700; color: #000; flex-shrink: 0; }
.user-info { flex: 1; }
.user-name  { font-size: 1.1rem; font-weight: 600; }
.user-email { font-size: 0.85rem; color: #888; margin: 4px 0; }
.grade-badge { display: inline-block; background: #2a1a3e; color: #aa88ff; font-size: 0.75rem; padding: 2px 10px; border-radius: 10px; }
.point-box   { text-align: right; }
.point-label { font-size: 0.75rem; color: #888; }
.point-value { font-size: 1.8rem; font-weight: 700; color: #5599ff; }
.point-value span { font-size: 1rem; }

.tabs { display: flex; gap: 4px; border-bottom: 1px solid #2a2a4a; margin-bottom: 24px; }
.tab-btn { padding: 10px 18px; background: none; border: none; color: #888; font-size: 0.9rem; cursor: pointer; border-bottom: 2px solid transparent; transition: all .2s; }
.tab-btn:hover  { color: #ccc; }
.tab-btn.active { color: #e0a820; border-bottom-color: #e0a820; }

.history-card { display: flex; gap: 16px; background: #14142a; border: 1px solid #2a2a4a; border-radius: 10px; padding: 16px; margin-bottom: 12px; align-items: flex-start; }
.thumb { width: 60px; height: 90px; object-fit: cover; border-radius: 6px; background: #1a1a2e; flex-shrink: 0; }
.hcard-body { flex: 1; }
.hcard-title  { font-weight: 600; margin-bottom: 6px; }
.hcard-meta   { font-size: 0.82rem; color: #888; margin-bottom: 4px; }
.hcard-seats  { font-size: 0.82rem; color: #aaa; margin-bottom: 4px; }
.hcard-amount { font-size: 0.9rem; color: #e0a820; font-weight: 600; margin-bottom: 6px; }
.res-badge { font-size: 0.72rem; padding: 2px 8px; border-radius: 10px; font-weight: 600; }
.res-badge.reserved   { background: #1a2e1a; color: #4caf85; }
.res-badge.cancelled  { background: #2a1a1a; color: #cc6666; }
.res-badge.used       { background: #1e1e2e; color: #888; }
.res-badge.ordered    { background: #1a2e1a; color: #4caf85; }
.res-badge.picked_up  { background: #1a1a2e; color: #5599ff; }
.cancel-btn { background: none; border: 1px solid #cc4444; color: #cc6666; padding: 6px 14px; border-radius: 6px; cursor: pointer; font-size: 0.82rem; white-space: nowrap; }
.item-list   { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 6px; }
.order-item  { background: #1e1e35; color: #aaa; font-size: 0.75rem; padding: 2px 8px; border-radius: 10px; }

.point-summary { background: #14142a; border: 1px solid #2a2a4a; border-radius: 10px; padding: 16px 20px; margin-bottom: 16px; font-size: 0.9rem; color: #aaa; }
.point-summary strong { color: #5599ff; font-size: 1.1rem; }
.point-row { display: flex; align-items: center; justify-content: space-between; padding: 12px 0; border-bottom: 1px solid #1e1e35; }
.point-desc { font-size: 0.9rem; }
.point-date { font-size: 0.78rem; color: #666; margin-top: 2px; }
.point-amount { font-weight: 600; font-size: 0.95rem; }
.point-amount.EARN   { color: #5599ff; }
.point-amount.USE    { color: #cc6666; }
.point-amount.EXPIRE { color: #666; }

.coupon-card { display: flex; background: #14142a; border: 1px solid #2a2a4a; border-radius: 10px; padding: 16px 20px; margin-bottom: 12px; justify-content: space-between; align-items: center; gap: 16px; transition: opacity .2s; }
.coupon-card.used, .coupon-card.expired { opacity: .4; }
.coupon-name   { font-weight: 600; margin-bottom: 4px; }
.coupon-desc   { font-size: 0.82rem; color: #888; margin-bottom: 4px; }
.coupon-target { font-size: 0.75rem; color: #5599ff; margin-bottom: 2px; }
.coupon-expire { font-size: 0.75rem; color: #666; }
.coupon-right  { text-align: right; flex-shrink: 0; }
.coupon-value  { font-size: 1.4rem; font-weight: 700; color: #e0a820; margin-bottom: 6px; }
.coupon-badge  { font-size: 0.72rem; padding: 2px 8px; border-radius: 10px; }
.coupon-badge.available { background: #1a2e1a; color: #4caf85; }
.coupon-badge.used      { background: #1e1e2e; color: #666; }
.coupon-badge.expired   { background: #1e1e2e; color: #666; }

.empty { color: #555; text-align: center; padding: 48px; }
</style>
