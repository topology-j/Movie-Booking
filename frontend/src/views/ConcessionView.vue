<template>
  <div class="concession-wrap">
    <h2 class="page-title">매점</h2>

    <div class="layout">
      <!-- 상품 목록 -->
      <div class="product-section">
        <div class="cat-tabs">
          <button v-for="c in categories" :key="c.v" :class="['cat-btn', { active: selCat===c.v }]" @click="selCat=c.v; loadProducts()">{{ c.label }}</button>
        </div>
        <div v-if="products.length===0" class="empty">상품이 없습니다.</div>
        <div class="product-grid">
          <div v-for="p in products" :key="p.product_id" class="product-card" @click="addProductToCart(p)">
            <div class="product-img">{{ p.category === 'FOOD' ? '🍿' : p.category === 'DRINK' ? '🥤' : p.category === 'SNACK' ? '🍟' : '🎁' }}</div>
            <div class="product-name">{{ p.name }}</div>
            <div class="product-brand">{{ p.brand_name }}</div>
            <div class="product-desc">{{ p.description }}</div>
            <div class="product-price">{{ fmt(p.price) }}원</div>
            <button class="add-btn">+ 담기</button>
          </div>
        </div>
      </div>

      <!-- 장바구니 -->
      <div class="cart-section">
        <h3>장바구니</h3>
        <div v-if="cart.length===0" class="cart-empty">상품을 선택해 주세요</div>
        <div v-else>
          <div v-for="item in cart" :key="item.product_id" class="cart-item">
            <div class="cart-name">{{ item.name }}</div>
            <div class="cart-qty">
              <button @click="dec(item)">-</button>
              <span>{{ item.qty }}</span>
              <button @click="item.qty++">+</button>
            </div>
            <div class="cart-price">{{ fmt(item.price * item.qty) }}원</div>
            <button class="del-btn" @click="removeFromCart(item)">✕</button>
          </div>

          <div class="cart-total">
            <span>소계</span><span>{{ fmt(originalAmount) }}원</span>
          </div>

          <!-- 쿠폰 -->
          <div class="cart-row">
            <label>쿠폰</label>
            <select v-model="selCouponId" class="sel">
              <option :value="null">쿠폰 없음</option>
              <option v-for="uc in conCoupons" :key="uc.user_coupon_id" :value="uc.user_coupon_id">
                {{ uc.name }} (-{{ uc.discount_method==='RATE' ? uc.discount_value+'%' : fmt(uc.discount_value)+'원' }})
              </option>
            </select>
          </div>
          <div class="cart-row" v-if="couponDiscount>0">
            <label>쿠폰 할인</label><span class="disc">-{{ fmt(couponDiscount) }}원</span>
          </div>

          <!-- 포인트 -->
          <div class="cart-row">
            <label>포인트</label>
            <div style="display:flex;gap:6px;align-items:center">
              <input v-model.number="usePoint" type="number" min="0" :max="auth.pointBalance" class="point-inp" />
              <span class="point-hint">{{ fmt(auth.pointBalance) }}P</span>
            </div>
          </div>

          <div class="cart-final">
            <span>최종 금액</span><span class="final-amt">{{ fmt(finalAmount) }}원</span>
          </div>

          <!-- 결제 수단 -->
          <div class="method-row">
            <button v-for="m in methods" :key="m.v" :class="['method-btn', { active: payMethod===m.v }]" @click="payMethod=m.v">{{ m.label }}</button>
          </div>

          <button class="checkout-btn" :disabled="paying || cart.length===0" @click="checkout">
            {{ paying ? '처리 중...' : `${fmt(finalAmount)}원 바로 결제` }}
          </button>
          <button class="cart-btn" :disabled="paying || cart.length===0" @click="sendCartToPayment">
            🛒 결제 페이지에 담기
          </button>
        </div>
      </div>
    </div>

    <!-- 완료 -->
    <div v-if="result" class="overlay" @click.self="result=null; cart=[]">
      <div class="result-box">
        <div class="result-icon">✓</div>
        <h3>주문 완료!</h3>
        <p>주문번호: #{{ result.concession_order_id }}</p>
        <p>결제금액: {{ fmt(result.final_amount) }}원</p>
        <p v-if="result.earn_point>0" class="earn">+{{ result.earn_point }}P 적립</p>
        <button class="go-btn" @click="result=null; cart=[]">계속 쇼핑</button>
        <button class="go-btn outline" @click="$router.push('/mypage')">마이페이지</button>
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

const products    = ref([]);
const cart        = ref([]);
const coupons     = ref([]);
const selCat      = ref("");
const selCouponId = ref(null);
const usePoint    = ref(0);
const payMethod   = ref("CARD");
const paying      = ref(false);
const result      = ref(null);

const categories = [
  { v: "", label: "전체" },
  { v: "FOOD",  label: "음식" },
  { v: "DRINK", label: "음료" },
  { v: "SNACK", label: "스낵" },
  { v: "SET",   label: "세트" },
];
const methods = [
  { v: "CARD", label: "카드" },
  { v: "KAKAO_PAY", label: "카카오페이" },
  { v: "NAVER_PAY", label: "네이버페이" },
];

const fmt = v => Number(v||0).toLocaleString("ko-KR");

const conCoupons = computed(() => coupons.value.filter(c => ["CONCESSION","ALL"].includes(c.target_type) && c.status==="AVAILABLE"));
const originalAmount = computed(() => cart.value.reduce((s,i) => s + i.price*i.qty, 0));
const couponDiscount = computed(() => {
  if (!selCouponId.value) return 0;
  const uc = coupons.value.find(c => c.user_coupon_id === selCouponId.value);
  if (!uc) return 0;
  if (uc.discount_method === "RATE") return Math.min(Math.floor(originalAmount.value * uc.discount_value / 100), uc.max_discount_amount || 999999);
  return uc.discount_value;
});
const finalAmount = computed(() => Math.max(0, originalAmount.value - couponDiscount.value - Math.min(usePoint.value, auth.pointBalance)));

function addProductToCart(p) {
  const existing = cart.value.find(i => i.product_id === p.product_id);
  if (existing) existing.qty++;
  else cart.value.push({ ...p, qty: 1 });
}
function dec(item)           { item.qty > 1 ? item.qty-- : removeFromCart(item); }
function removeFromCart(item){ cart.value = cart.value.filter(i => i.product_id !== item.product_id); }

async function loadProducts() {
  products.value = await api.getProducts(selCat.value || undefined);
}

async function checkout() {
  if (paying.value) return;
  paying.value = true;
  try {
    await api.createConcessionOrder({
      ...auth.orderIdentity,
      items:   cart.value.map(i => ({ product_id: i.product_id, quantity: i.qty })),
    });
    router.push("/payment");
  } catch (e) { alert(e.message); }
  finally { paying.value = false; }
}

async function sendCartToPayment() {
  if (paying.value) return;
  if (cart.value.length === 0) return;
  paying.value = true;
  try {
    await api.createConcessionOrder({
      ...auth.orderIdentity,
      items:   cart.value.map(i => ({ product_id: i.product_id, quantity: i.qty })),
    });
    router.push("/payment");
  } catch (e) { alert(e.message); }
  finally { paying.value = false; }
}

onMounted(async () => {
  await loadProducts();
  if (auth.isLoggedIn) coupons.value = await api.getUserCoupons(auth.userId);
});
</script>

<style scoped>
.page-title { font-size: 1.3rem; margin-bottom: 24px; }
.layout { display: grid; grid-template-columns: 1fr 320px; gap: 24px; align-items: start; }

.cat-tabs { display: flex; gap: 8px; margin-bottom: 16px; }
.cat-btn { background: #1a1a2e; border: 1px solid #2a2a4a; color: #888; padding: 6px 14px; border-radius: 20px; cursor: pointer; font-size: 0.82rem; }
.cat-btn.active { background: #e0a820; border-color: #e0a820; color: #000; font-weight: 600; }

.product-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(160px,1fr)); gap: 14px; }
.product-card { background: #14142a; border: 1px solid #2a2a4a; border-radius: 10px; padding: 16px; cursor: pointer; transition: all .2s; text-align: center; }
.product-card:hover { border-color: #5555cc; transform: translateY(-2px); }
.product-img   { font-size: 2rem; margin-bottom: 8px; }
.product-name  { font-weight: 600; font-size: 0.9rem; margin-bottom: 4px; }
.product-brand { font-size: 0.72rem; color: #666; margin-bottom: 4px; }
.product-desc  { font-size: 0.75rem; color: #888; margin-bottom: 8px; }
.product-price { color: #e0a820; font-weight: 600; margin-bottom: 8px; }
.add-btn { background: #1e2a3e; border: 1px solid #5599ff; color: #5599ff; padding: 4px 14px; border-radius: 6px; cursor: pointer; font-size: 0.8rem; width: 100%; }
.add-btn:hover { background: #5599ff; color: #fff; }

.cart-section { background: #14142a; border: 1px solid #2a2a4a; border-radius: 12px; padding: 20px; position: sticky; top: 80px; }
.cart-section h3 { font-size: 1rem; margin-bottom: 16px; }
.cart-empty { color: #555; text-align: center; padding: 24px; font-size: 0.85rem; }
.cart-item { display: flex; align-items: center; gap: 8px; padding: 8px 0; border-bottom: 1px solid #1e1e35; }
.cart-name  { flex: 1; font-size: 0.85rem; }
.cart-qty   { display: flex; align-items: center; gap: 6px; }
.cart-qty button { background: #1e2a3e; border: 1px solid #3a4a6a; color: #aaa; width: 22px; height: 22px; border-radius: 4px; cursor: pointer; font-size: 0.85rem; }
.cart-qty span { min-width: 20px; text-align: center; font-size: 0.9rem; }
.cart-price { font-size: 0.85rem; color: #e0a820; min-width: 60px; text-align: right; }
.del-btn { background: none; border: none; color: #555; cursor: pointer; font-size: 0.85rem; }
.cart-total { display: flex; justify-content: space-between; padding: 10px 0; border-top: 1px solid #2a2a4a; margin-top: 4px; font-size: 0.9rem; color: #aaa; }
.cart-final { display: flex; justify-content: space-between; padding: 12px 0; border-top: 1px solid #333; margin-top: 4px; font-weight: 600; }
.final-amt { color: #4caf85; font-size: 1.1rem; }
.cart-row { display: flex; align-items: center; justify-content: space-between; padding: 8px 0; border-bottom: 1px solid #1e1e35; gap: 8px; font-size: 0.85rem; }
.cart-row label { color: #888; }
.disc { color: #cc6666; font-size: 0.85rem; }
.sel { background: #1e1e35; border: 1px solid #3a3a5a; color: #e8e8f0; border-radius: 6px; padding: 4px 8px; font-size: 0.8rem; max-width: 160px; }
.point-inp  { background: #1e1e35; border: 1px solid #3a3a5a; color: #e8e8f0; border-radius: 6px; padding: 4px 8px; width: 80px; text-align: right; font-size: 0.85rem; }
.point-hint { font-size: 0.72rem; color: #5599ff; }
.method-row { display: flex; gap: 6px; margin: 12px 0; }
.method-btn { flex: 1; background: #1a1a2e; border: 1px solid #2a2a4a; color: #888; padding: 6px; border-radius: 6px; cursor: pointer; font-size: 0.78rem; }
.method-btn.active { background: #1e2a3e; border-color: #5599ff; color: #5599ff; }
.checkout-btn { width: 100%; padding: 12px; background: linear-gradient(135deg,#e0a820,#c48b00); border: none; border-radius: 8px; color: #000; font-weight: 700; cursor: pointer; }
.checkout-btn:disabled { opacity: .5; cursor: default; }
.cart-btn { width: 100%; padding: 10px; margin-top: 8px; background: none; border: 1px solid #5599ff; border-radius: 8px; color: #5599ff; font-weight: 600; font-size: 0.85rem; cursor: pointer; }
.cart-btn:hover:not(:disabled) { background: #1e2a3e; }
.cart-btn:disabled { opacity: .5; cursor: default; }

.empty { color: #555; text-align: center; padding: 40px; }
.overlay { position: fixed; inset: 0; background: rgba(0,0,0,.7); display: flex; align-items: center; justify-content: center; z-index: 999; }
.result-box { background: #14142a; border: 1px solid #2a2a4a; border-radius: 16px; padding: 36px; text-align: center; width: 320px; }
.result-icon { font-size: 2.5rem; color: #4caf85; margin-bottom: 10px; }
.result-box h3 { margin-bottom: 14px; }
.result-box p { color: #aaa; margin-bottom: 6px; font-size: 0.9rem; }
.earn { color: #5599ff !important; font-weight: 600; }
.go-btn { display: block; width: 100%; padding: 10px; margin-top: 10px; background: #e0a820; border: none; border-radius: 8px; color: #000; font-weight: 600; cursor: pointer; }
.go-btn.outline { background: none; border: 1px solid #444; color: #aaa; }

@media (max-width: 700px) { .layout { grid-template-columns: 1fr; } }
</style>
