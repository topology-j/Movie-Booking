<template>
  <div class="payment-view">
    <h1 class="page-title">결제</h1>

    <div v-if="loading" class="state">결제 대기 항목을 불러오는 중...</div>

    <div v-else-if="error" class="state error">
      <p>결제 정보를 불러오지 못했습니다.</p>
      <p class="sub">{{ error }}</p>
      <button class="outline-btn" @click="load">다시 시도</button>
    </div>

    <div v-else-if="!hasPendingItems" class="state">
      <p>결제 대기 중인 항목이 없습니다.</p>
      <p class="sub">영화 예매, 매점 주문, 액티비티 예약 후 결제 페이지에 담아 주세요.</p>
    </div>

    <div v-else class="layout">
      <div class="items-col">
        <section v-if="pending.reservations.length">
          <h2 class="section-title">영화 예매</h2>
          <div
            v-for="r in pending.reservations"
            :key="'M' + r.reservation_id"
            class="item-card"
            :class="{ selected: isSelected('MOVIE', r.reservation_id) }"
            @click="toggle('MOVIE', r.reservation_id, r.original_amount)"
          >
            <input
              type="checkbox"
              :checked="isSelected('MOVIE', r.reservation_id)"
              @click.stop
              @change="toggle('MOVIE', r.reservation_id, r.original_amount)"
            />
            <div class="item-info">
              <strong>{{ r.title }}</strong>
              <span>{{ r.cinema_name }} · {{ r.theater_name }}</span>
              <span>{{ r.screening_date }} {{ r.start_time }} ~ {{ r.end_time }}</span>
              <span v-if="r.seats">좌석: {{ r.seats }}</span>
            </div>
            <div class="item-amount">{{ fmt(r.original_amount) }}원</div>
            <div class="item-btns">
              <button class="single-pay-btn" @click.stop="openPaymentModal([toPayItem('MOVIE', r.reservation_id, r.original_amount)])">개별 결제</button>
              <button class="cancel-btn" @click.stop="cancelReservation(r.reservation_id)">취소</button>
            </div>
          </div>
        </section>

        <section v-if="pending.concession_orders.length">
          <h2 class="section-title">매점/먹거리</h2>
          <div
            v-for="co in pending.concession_orders"
            :key="'C' + co.concession_order_id"
            class="item-card"
            :class="{ selected: isSelected('CONCESSION', co.concession_order_id) }"
            @click="toggle('CONCESSION', co.concession_order_id, co.original_amount)"
          >
            <input
              type="checkbox"
              :checked="isSelected('CONCESSION', co.concession_order_id)"
              @click.stop
              @change="toggle('CONCESSION', co.concession_order_id, co.original_amount)"
            />
            <div class="item-info">
              <strong>매점 주문 #{{ co.concession_order_id }}</strong>
              <span v-for="it in co.items" :key="it.concession_order_item_id">
                {{ it.product_name }} × {{ it.quantity }}
              </span>
            </div>
            <div class="item-amount">{{ fmt(co.original_amount) }}원</div>
            <div class="item-btns">
              <button class="single-pay-btn" @click.stop="openPaymentModal([toPayItem('CONCESSION', co.concession_order_id, co.original_amount)])">개별 결제</button>
              <button class="cancel-btn" @click.stop="cancelConcession(co.concession_order_id)">취소</button>
            </div>
          </div>
        </section>

        <section v-if="pending.activity_reservations.length">
          <h2 class="section-title">액티비티</h2>
          <div
            v-for="ar in pending.activity_reservations"
            :key="'A' + ar.activity_reservation_id"
            class="item-card"
            :class="{ selected: isSelected('ACTIVITY', ar.activity_reservation_id) }"
            @click="toggle('ACTIVITY', ar.activity_reservation_id, ar.original_amount)"
          >
            <input
              type="checkbox"
              :checked="isSelected('ACTIVITY', ar.activity_reservation_id)"
              @click.stop
              @change="toggle('ACTIVITY', ar.activity_reservation_id, ar.original_amount)"
            />
            <div class="item-info">
              <strong>{{ ar.activity_name }}</strong>
              <span>{{ ar.use_date }} {{ ar.start_time }} ~ {{ ar.end_time }}</span>
              <span>인원: {{ ar.people_count }}명</span>
            </div>
            <div class="item-amount">{{ fmt(ar.original_amount) }}원</div>
            <div class="item-btns">
              <button class="single-pay-btn" @click.stop="openPaymentModal([toPayItem('ACTIVITY', ar.activity_reservation_id, ar.original_amount)])">개별 결제</button>
              <button class="cancel-btn" @click.stop="cancelActivity(ar.activity_reservation_id)">취소</button>
            </div>
          </div>
        </section>
      </div>

      <aside class="summary-col">
        <h2 class="section-title">선택 항목 결제</h2>

        <div v-if="selectedItems.length" class="selected-list">
          <div v-for="item in selectedItems" :key="item.type + item.order_id" class="selected-item-card">
            <!-- 영화 -->
            <div v-if="item.type === 'MOVIE'" class="sel-info">
              <span class="sel-title">{{ selReservation(item.order_id)?.title || `영화 #${item.order_id}` }}</span>
              <span class="sel-sub">{{ selReservation(item.order_id)?.screening_date }} {{ selReservation(item.order_id)?.start_time }}~{{ selReservation(item.order_id)?.end_time }}</span>
              <span class="sel-sub">{{ selReservation(item.order_id)?.cinema_name }} · {{ selReservation(item.order_id)?.theater_name }}</span>
              <span class="sel-sub" v-if="selReservation(item.order_id)?.seats">좌석: {{ selReservation(item.order_id)?.seats }}</span>
            </div>
            <!-- 액티비티 -->
            <div v-else-if="item.type === 'ACTIVITY'" class="sel-info">
              <span class="sel-title">{{ selActivity(item.order_id)?.activity_name || `액티비티 #${item.order_id}` }}</span>
              <span class="sel-sub">{{ selActivity(item.order_id)?.use_date }} {{ selActivity(item.order_id)?.start_time }}~{{ selActivity(item.order_id)?.end_time }}</span>
              <span class="sel-sub">인원: {{ selActivity(item.order_id)?.people_count }}명</span>
            </div>
            <!-- 매점 -->
            <div v-else-if="item.type === 'CONCESSION'" class="sel-info">
              <span class="sel-title">매점 주문 #{{ item.order_id }}</span>
              <span class="sel-sub" v-for="it in (selConcession(item.order_id)?.items || [])" :key="it.concession_order_item_id">
                {{ it.product_name }} × {{ it.quantity }}
              </span>
            </div>
            <div class="sel-right">
              <span class="sel-amount">{{ fmt(item.amount) }}원</span>
              <button class="sel-pay-btn" @click="openPaymentModal([toPayItem(item.type, item.order_id, item.amount)])">개별 결제</button>
              <button class="sel-del-btn" @click="deleteSelectedItem(item)">삭제</button>
            </div>
          </div>
        </div>
        <div v-else class="no-selected">선택된 항목 없음</div>

        <div class="summary-row">
          <span>선택 항목</span>
          <span>{{ selectedItems.length }}개</span>
        </div>
        <div class="summary-row">
          <span>주문 금액</span>
          <span>{{ fmt(totalOriginal) }}원</span>
        </div>
        <template v-if="auth.isLoggedIn && !auth.isGuest">
          <div v-if="membershipDiscount > 0" class="summary-row discount">
            <span>회원 할인</span>
            <span>-{{ fmt(membershipDiscount) }}원</span>
          </div>

          <div class="form-row">
            <label>쿠폰</label>
            <select v-model="selectedCoupon" :disabled="!selectedItems.length">
              <option :value="null">선택 안함</option>
              <option v-for="c in availableCoupons" :key="c.user_coupon_id" :value="c">
                {{ c.name }} ({{ couponDesc(c) }})
              </option>
            </select>
          </div>
          <div v-if="couponDiscount > 0" class="summary-row discount">
            <span>쿠폰 할인</span>
            <span>-{{ fmt(couponDiscount) }}원</span>
          </div>

          <div class="form-row">
            <label>포인트 사용 <small>보유 {{ fmt(user?.point_balance || 0) }}P</small></label>
            <div class="point-row">
              <input type="number" v-model.number="usePoint" min="0" :max="maxPoint" :disabled="!selectedItems.length" @input="clampPoint" />
              <button class="outline-btn" :disabled="!selectedItems.length" @click="usePoint = maxPoint">전액</button>
            </div>
          </div>
          <div v-if="clampedPoint > 0" class="summary-row discount">
            <span>포인트 사용</span>
            <span>-{{ fmt(clampedPoint) }}원</span>
          </div>
        </template>
        <div v-else class="guest-notice">비회원은 쿠폰·포인트 혜택이 적용되지 않습니다.</div>

        <div class="divider"></div>
        <div class="summary-row final">
          <span>최종 결제 금액</span>
          <span>{{ fmt(finalAmount) }}원</span>
        </div>

        <button class="pay-btn" :disabled="!selectedItems.length || paying" @click="openPaymentModal(selectedItems)">
          {{ selectedItems.length ? `선택 결제 (${selectedItems.length}개)` : '항목을 선택하세요' }}
        </button>
        <button class="pay-btn all-btn" :disabled="!hasPendingItems || paying" @click="payAll">
          모두 결제 ({{ totalPendingCount }}개)
        </button>
      </aside>
    </div>

    <div v-if="paymentModalOpen" class="modal-bg" @click.self="closePaymentModal">
      <div class="modal payment-modal">
        <div class="modal-body">
          <h2>결제 정보 입력</h2>

          <div class="summary-box">
            <div class="summary-row"><span>결제 항목</span><span>{{ modalItems.length }}개</span></div>
            <div class="summary-row"><span>주문 금액</span><span>{{ fmt(modalAmounts.original) }}원</span></div>
            <div class="summary-row discount"><span>할인 금액</span><span>-{{ fmt(modalAmounts.discount) }}원</span></div>
            <div class="summary-row final"><span>최종 결제 금액</span><span>{{ fmt(modalAmounts.final) }}원</span></div>
          </div>

          <div class="method-label">결제 수단 선택</div>
          <div class="method-grid">
            <button v-for="m in paymentMethods" :key="m.key"
              :class="['method-btn', { active: payForm.method === m.key }]"
              @click="setMethod(m.key)">{{ m.label }}</button>
          </div>

          <!-- 신용카드 -->
          <div v-if="payForm.method === 'CARD'" class="pay-form-box">
            <div class="pay-form-title">카드 정보 입력</div>
            <div class="form-grid">
              <label>카드사<select v-model="payForm.cardCompany"><option value="">선택</option><option>신한카드</option><option>국민카드</option><option>현대카드</option><option>삼성카드</option><option>롯데카드</option><option>하나카드</option><option>우리카드</option></select></label>
              <label>카드번호<input :value="payForm.cardNumber" inputmode="numeric" placeholder="숫자만 입력" @input="fmtCard" maxlength="19" /></label>
              <label>유효기간<input :value="payForm.expiry" placeholder="MM/YY" maxlength="5" @input="fmtExpiry" /></label>
              <label>CVC<input :value="payForm.cvc" inputmode="numeric" placeholder="3자리" maxlength="3" type="password" @input="fmtCvc" /></label>
              <label>카드 비밀번호 앞 2자리<input :value="payForm.cardPassword" inputmode="numeric" placeholder="2자리" maxlength="2" type="password" @input="fmtCardPassword" /></label>
            </div>
          </div>

          <!-- 계좌이체 -->
          <div v-else-if="payForm.method === 'BANK_TRANSFER'" class="pay-form-box">
            <div class="pay-form-title">계좌 정보 입력</div>
            <div class="form-grid">
              <label>은행명<select v-model="payForm.bankName"><option value="">선택</option><option>국민은행</option><option>신한은행</option><option>우리은행</option><option>하나은행</option><option>농협은행</option><option>기업은행</option><option>카카오뱅크</option><option>토스뱅크</option></select></label>
              <label>계좌번호<input v-model="payForm.accountNumber" inputmode="numeric" placeholder="-없이 숫자만 입력" /></label>
              <label>예금주명<input v-model="payForm.accountHolder" placeholder="홍길동" /></label>
              <label>계좌 비밀번호<input :value="payForm.accountPassword" type="password" inputmode="numeric" placeholder="계좌 비밀번호" @input="fmtAccountPassword" /></label>
            </div>
          </div>

          <!-- 카카오페이 / 토스페이 -->
          <div v-else-if="['KAKAO_PAY','NAVER_PAY','TOSS_PAY','PAYCO'].includes(payForm.method)" class="pay-form-box">
            <div class="pay-form-title">{{ methodLabel(payForm.method) }} 정보 입력</div>
            <div class="form-grid single">
              <label>연동 전화번호
                <div class="phone-input">
                  <span class="phone-prefix">010</span>
                  <input :value="easyPayPhoneSuffix" inputmode="numeric" placeholder="0000-0000" maxlength="9" @input="fmtPhone" />
                </div>
              </label>
            </div>
            <p class="pay-hint">{{ methodLabel(payForm.method) }}에 등록된 전화번호를 입력하세요.</p>
          </div>

          <!-- 삼성페이 -->
          <div v-else-if="payForm.method === 'SAMSUNG_PAY'" class="pay-form-box">
            <div class="pay-form-title">삼성페이 정보 입력</div>
            <div class="form-grid single">
              <label>PIN (6자리)<input :value="payForm.easyPayId" inputmode="numeric" maxlength="6" type="password" placeholder="6자리 숫자" @input="fmtSamsungPin" /></label>
            </div>
            <p class="pay-hint">삼성페이 앱에서 설정한 6자리 PIN을 입력하세요.</p>
          </div>

          <p v-if="formError" class="form-error">{{ formError }}</p>
        </div>

        <div class="modal-footer">
          <p v-if="formError" class="footer-form-error">{{ formError }}</p>
          <button class="outline" @click="closePaymentModal">취소</button>
          <button :disabled="paying" @click="confirmPayment">{{ paying ? '결제 중...' : '결제하기' }}</button>
        </div>
      </div>
    </div>

    <div v-if="result" class="modal-bg" @click.self="closeResultModal">
      <div class="modal">
        <!-- 성공 -->
        <template v-if="result.success">
          <div class="result-icon success-icon">✓</div>
          <h2 class="result-title success">결제 완료</h2>
          <div class="result-row"><span>결제 번호</span><span>#{{ result.payment_id }}</span></div>
          <div class="result-row"><span>결제 항목</span><span>{{ result.item_count }}개</span></div>
          <div class="result-row"><span>주문 금액</span><span>{{ fmt(result.original_amount) }}원</span></div>
          <div class="result-row final"><span>최종 결제 금액</span><span>{{ fmt(result.final_amount) }}원</span></div>
          <div v-if="result.earn_point > 0" class="result-row earn"><span>적립 포인트</span><span>+{{ fmt(result.earn_point) }}P</span></div>
          <div class="modal-actions">
            <button @click="goMypage">마이페이지</button>
            <button class="outline" @click="closeResultModal">닫기</button>
          </div>
        </template>
        <!-- 실패 -->
        <template v-else>
          <div class="result-icon fail-icon">✕</div>
          <h2 class="result-title fail">결제 실패</h2>
          <p class="result-msg">{{ result.message }}</p>
          <div class="modal-actions">
            <button @click="result = null; paymentModalOpen = true">다시 시도</button>
            <button class="outline" @click="closeResultModal">닫기</button>
          </div>
        </template>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import api from '@/api'

const router = useRouter()
const route = useRoute()
const auth   = useAuthStore()

const paymentMethods = [
  { key: 'CARD',          label: '신용카드' },
  { key: 'BANK_TRANSFER', label: '계좌이체' },
  { key: 'KAKAO_PAY',     label: '카카오페이' },
  { key: 'NAVER_PAY',     label: '네이버페이' },
  { key: 'SAMSUNG_PAY',   label: '삼성페이' },
  { key: 'TOSS_PAY',      label: '토스페이' },
  { key: 'PAYCO',         label: '페이코' },
]
function methodLabel(key) {
  return paymentMethods.find(m => m.key === key)?.label || key
}

const loading = ref(true)
const paying = ref(false)
const error = ref(null)
const pending = ref({ reservations: [], activity_reservations: [], concession_orders: [] })
const user = ref(null)
const coupons = ref([])
const selectedItems = ref([])
const selectedCoupon = ref(null)
const usePoint = ref(0)
const result = ref(null)

const paymentModalOpen = ref(false)
const modalItems = ref([])
const formError = ref('')
const payForm = ref(blankPayForm())

onMounted(async () => {
  await load()
})

async function load({ selectPending = true } = {}) {
  loading.value = true
  error.value = null
  try {
    const pendingData = await api.getPendingOrders({ userId: auth.userId, guestId: auth.guestId })
    const [userData, couponData] = auth.isLoggedIn
      ? await Promise.all([api.getUser(auth.userId), api.getUserCoupons(auth.userId)])
      : [null, []]
    pending.value = pendingData
    user.value = userData
    coupons.value = couponData.filter(c => c.status === 'AVAILABLE')
    selectedItems.value = selectPending ? initialSelectedItems(pendingData) : []
  } catch (e) {
    error.value = e.message || '서버에 연결할 수 없습니다.'
  } finally {
    loading.value = false
  }
}

const fmt = v => Number(v || 0).toLocaleString('ko-KR')
function initialSelectedItems(pendingData) {
  const type = String(route.query.type || '').toUpperCase()
  const id = Number(route.query.id)
  if (type && id) {
    const targeted = findPendingPayItem(pendingData, type, id)
    return targeted ? [targeted] : []
  }
  return [
    ...pendingData.reservations.map(r => toPayItem('MOVIE', r.reservation_id, r.original_amount)),
    ...pendingData.concession_orders.map(co => toPayItem('CONCESSION', co.concession_order_id, co.original_amount)),
    ...pendingData.activity_reservations.map(ar => toPayItem('ACTIVITY', ar.activity_reservation_id, ar.original_amount)),
  ]
}

function findPendingPayItem(pendingData, type, id) {
  if (type === 'MOVIE') {
    const r = pendingData.reservations.find(item => item.reservation_id === id)
    return r ? toPayItem('MOVIE', r.reservation_id, r.original_amount) : null
  }
  if (type === 'CONCESSION') {
    const co = pendingData.concession_orders.find(item => item.concession_order_id === id)
    return co ? toPayItem('CONCESSION', co.concession_order_id, co.original_amount) : null
  }
  if (type === 'ACTIVITY') {
    const ar = pendingData.activity_reservations.find(item => item.activity_reservation_id === id)
    return ar ? toPayItem('ACTIVITY', ar.activity_reservation_id, ar.original_amount) : null
  }
  return null
}
const hasPendingItems = computed(() => pending.value.reservations.length + pending.value.activity_reservations.length + pending.value.concession_orders.length > 0)
const totalOriginal = computed(() => selectedItems.value.reduce((sum, item) => sum + item.amount, 0))
const membershipDiscount = computed(() => user.value?.discount_rate ? Math.floor(totalOriginal.value * user.value.discount_rate / 100) : 0)
const afterMembership = computed(() => Math.max(0, totalOriginal.value - membershipDiscount.value))
const couponDiscount = computed(() => getCouponDiscount(afterMembership.value))
const afterCoupon = computed(() => Math.max(0, afterMembership.value - couponDiscount.value))
const maxPoint = computed(() => Math.min(user.value?.point_balance || 0, afterCoupon.value))
const clampedPoint = computed(() => Math.min(Number(usePoint.value || 0), maxPoint.value))
const finalAmount = computed(() => Math.max(0, afterCoupon.value - clampedPoint.value))
const totalPendingCount = computed(() =>
  pending.value.reservations.length + pending.value.activity_reservations.length + pending.value.concession_orders.length
)
const allPendingItems = computed(() => [
  ...pending.value.reservations.map(r => toPayItem('MOVIE', r.reservation_id, r.original_amount)),
  ...pending.value.concession_orders.map(co => toPayItem('CONCESSION', co.concession_order_id, co.original_amount)),
  ...pending.value.activity_reservations.map(ar => toPayItem('ACTIVITY', ar.activity_reservation_id, ar.original_amount)),
])
const selectedTypes = computed(() => [...new Set(selectedItems.value.map(i => i.type))])
const easyPayPhoneSuffix = computed(() => {
  const digits = String(payForm.value.easyPayId || '').replace(/\D/g, '')
  const suffix = digits.startsWith('010') ? digits.slice(3, 11) : digits.slice(0, 8)
  return suffix.length > 4 ? suffix.slice(0, 4) + '-' + suffix.slice(4) : suffix
})
const availableCoupons = computed(() => {
  const allowed = selectedTypes.value.length === 1 ? [selectedTypes.value[0], 'ALL'] : ['ALL']
  return coupons.value.filter(c => allowed.includes(c.target_type))
})
const modalAmounts = computed(() => {
  const original = modalItems.value.reduce((sum, item) => sum + item.amount, 0)
  const membership = user.value?.discount_rate ? Math.floor(original * user.value.discount_rate / 100) : 0
  const coupon = modalItems.value.length === selectedItems.value.length ? couponDiscount.value : 0
  const point = modalItems.value.length === selectedItems.value.length ? clampedPoint.value : 0
  return { original, discount: membership + coupon + point, final: Math.max(0, original - membership - coupon - point) }
})

function toPayItem(type, orderId, amount) {
  return { type, order_id: orderId, amount: Number(amount || 0) }
}

function selReservation(id) {
  return pending.value.reservations.find(r => r.reservation_id === id) || null
}
function selActivity(id) {
  return pending.value.activity_reservations.find(a => a.activity_reservation_id === id) || null
}
function selConcession(id) {
  return pending.value.concession_orders.find(c => c.concession_order_id === id) || null
}

function isSelected(type, id) {
  return selectedItems.value.some(i => i.type === type && i.order_id === id)
}

function toggle(type, id, amount) {
  const idx = selectedItems.value.findIndex(i => i.type === type && i.order_id === id)
  if (idx >= 0) selectedItems.value.splice(idx, 1)
  else selectedItems.value.push(toPayItem(type, id, amount))
  resetAdjustments()
}

function getCouponDiscount(baseAmount) {
  const c = selectedCoupon.value
  if (!c) return 0
  if (c.discount_method === 'RATE') {
    return Math.min(Math.floor(baseAmount * c.discount_value / 100), c.max_discount_amount || 999999)
  }
  return Math.min(c.discount_value, baseAmount)
}

function couponDesc(c) {
  if (c.discount_method === 'RATE') {
    return `${c.discount_value}%${c.max_discount_amount ? ` 최대 ${fmt(c.max_discount_amount)}원` : ''}`
  }
  return `${fmt(c.discount_value)}원`
}

function clampPoint() {
  if (usePoint.value > maxPoint.value) usePoint.value = maxPoint.value
  if (usePoint.value < 0) usePoint.value = 0
}

function payAll() {
  selectedItems.value = [...allPendingItems.value]
  openPaymentModal(allPendingItems.value)
}

function resetAdjustments() {
  selectedCoupon.value = null
  usePoint.value = 0
}

function itemKey(item) {
  return `${item.type}:${item.order_id}`
}

function pendingItemKeys() {
  return new Set(allPendingItems.value.map(itemKey))
}

async function resetAfterDelete(deletedItem) {
  const deletedKey = deletedItem ? itemKey(deletedItem) : null
  const remainingSelected = selectedItems.value.filter(item => itemKey(item) !== deletedKey)
  resetAdjustments()
  modalItems.value = []
  paymentModalOpen.value = false
  if (route.query.type || route.query.id) {
    await router.replace({ path: '/payment' })
  }
  await load({ selectPending: false })
  const liveKeys = pendingItemKeys()
  selectedItems.value = remainingSelected.filter(item => liveKeys.has(itemKey(item)))
}

async function deleteSelectedItem(item) {
  if (!confirm('선택한 항목을 삭제하시겠습니까?')) return
  try {
    if (item.type === 'MOVIE') {
      await api.cancelReservation(item.order_id, auth.orderIdentity)
    } else if (item.type === 'CONCESSION') {
      await api.cancelConcessionOrder(item.order_id, auth.orderIdentity)
    } else if (item.type === 'ACTIVITY') {
      await api.cancelActivityReservation(item.order_id, auth.orderIdentity)
    }
    await resetAfterDelete(item)
  } catch (e) {
    alert(e.message)
  }
}

async function cancelReservation(id) {
  if (!confirm('예매를 취소하시겠습니까?')) return
  try {
    await api.cancelReservation(id, auth.orderIdentity)
    await resetAfterDelete({ type: 'MOVIE', order_id: id })
  } catch (e) { alert(e.message) }
}
async function cancelConcession(id) {
  if (!confirm('매점 주문을 취소하시겠습니까?')) return
  try {
    await api.cancelConcessionOrder(id, auth.orderIdentity)
    await resetAfterDelete({ type: 'CONCESSION', order_id: id })
  } catch (e) { alert(e.message) }
}
async function cancelActivity(id) {
  if (!confirm('액티비티 예약을 취소하시겠습니까?')) return
  try {
    await api.cancelActivityReservation(id, auth.orderIdentity)
    await resetAfterDelete({ type: 'ACTIVITY', order_id: id })
  } catch (e) { alert(e.message) }
}

function openPaymentModal(items) {
  if (!items.length || paying.value) return
  modalItems.value = items.map(i => ({ ...i }))
  payForm.value = blankPayForm()
  formError.value = ''
  paymentModalOpen.value = true
}

function closePaymentModal() {
  paymentModalOpen.value = false
  formError.value = ''
}

function setMethod(method) {
  payForm.value = { ...blankPayForm(), method }
  formError.value = ''
}

function blankPayForm() {
  return {
    method: 'CARD',
    cardCompany: '', cardNumber: '', expiry: '', cvc: '', cardPassword: '',
    bankName: '', accountNumber: '', accountHolder: '', accountPassword: '',
    easyPayId: '',
  }
}

function fmtCard(e) {
  let v = e.target.value.replace(/\D/g, '').slice(0, 16)
  v = v.replace(/(.{4})/g, '$1 ').trim()
  payForm.value.cardNumber = v
}
function fmtExpiry(e) {
  let v = e.target.value.replace(/\D/g, '').slice(0, 4)
  if (v.length >= 3) v = v.slice(0, 2) + '/' + v.slice(2)
  payForm.value.expiry = v
}
function fmtCvc(e) {
  payForm.value.cvc = e.target.value.replace(/\D/g, '').slice(0, 3)
}
function fmtCardPassword(e) {
  payForm.value.cardPassword = e.target.value.replace(/\D/g, '').slice(0, 2)
}
function fmtAccountPassword(e) {
  payForm.value.accountPassword = e.target.value.replace(/\D/g, '')
}
function fmtSamsungPin(e) {
  payForm.value.easyPayId = e.target.value.replace(/\D/g, '').slice(0, 6)
}

function fmtPhone(e) {
  const suffix = e.target.value.replace(/\D/g, '').slice(0, 8)
  payForm.value.easyPayId = suffix.length > 4
    ? `010-${suffix.slice(0, 4)}-${suffix.slice(4)}`
    : `010-${suffix}`
}

function validatePayForm() {
  const f = payForm.value
  const digits = v => /^\d+$/.test(v)
  const onlyDigits = v => String(v || '').replace(/\D/g, '')
  if (f.method === 'CARD') {
    if (!f.cardCompany) return '카드 정보를 입력해 주세요. 카드사를 선택해 주세요.'
    if (!f.cardNumber || f.cardNumber.replace(/\s/g,'').length < 16) return '카드 정보를 입력해 주세요. 카드번호 16자리를 입력해 주세요.'
    if (!f.expiry || f.expiry.length < 5) return '유효기간을 입력해 주세요. (MM/YY)'
    if (!digits(f.cvc) || f.cvc.length < 3) return 'CVC는 숫자 3자리를 입력해 주세요.'
    if (!digits(f.cardPassword) || f.cardPassword.length < 2) return '카드 비밀번호 앞 2자리는 숫자로 입력해 주세요.'
  } else if (f.method === 'BANK_TRANSFER') {
    if (!f.bankName) return '계좌 정보를 입력해 주세요. 은행을 선택해 주세요.'
    if (!f.accountNumber) return '계좌 정보를 입력해 주세요. 계좌번호를 입력해 주세요.'
    if (!digits(f.accountNumber)) return '계좌번호는 숫자만 입력해 주세요.'
    if (!f.accountHolder) return '예금주명을 입력해 주세요.'
    if (!digits(f.accountPassword)) return '계좌 비밀번호는 숫자로 입력해 주세요.'
  } else if (f.method === 'SAMSUNG_PAY') {
    if (!digits(f.easyPayId) || f.easyPayId.length < 6) return '삼성페이 PIN은 숫자 6자리를 입력해 주세요.'
  } else if (['KAKAO_PAY','NAVER_PAY','TOSS_PAY','PAYCO'].includes(f.method)) {
    const phoneDigits = onlyDigits(f.easyPayId)
    if (phoneDigits.length !== 11 || !phoneDigits.startsWith('010')) {
      return `${methodLabel(f.method)} 전화번호를 입력해 주세요. 앞자리는 010으로 고정됩니다.`
    }
  } else {
    if (!f.easyPayId) return `${methodLabel(f.method)} 정보를 입력해 주세요.`
  }
  return ''
}

async function confirmPayment() {
  formError.value = validatePayForm()
  if (formError.value) {
    result.value = { success: false, message: formError.value }
    paymentModalOpen.value = false
    return
  }
  if (paying.value) return
  paying.value = true
  const usesSelectedSummary = modalItems.value.length === selectedItems.value.length
  try {
    const res = await api.checkout({
      ...auth.orderIdentity,
      items: modalItems.value.map(i => ({ type: i.type, order_id: i.order_id })),
      method: payForm.value.method,
      use_point: auth.isLoggedIn && usesSelectedSummary ? clampedPoint.value : 0,
      user_coupon_id: auth.isLoggedIn && usesSelectedSummary ? selectedCoupon.value?.user_coupon_id || null : null,
      mock_payment_info: { ...payForm.value },
    })
    if (auth.isLoggedIn) {
      auth.updatePointBalance((user.value.point_balance || 0) - (usesSelectedSummary ? clampedPoint.value : 0) + res.earn_point)
    }
    result.value = { ...res, success: true }
    paymentModalOpen.value = false
    await load()
  } catch (e) {
    result.value = { success: false, message: e.message || '결제에 실패했습니다.' }
    paymentModalOpen.value = false
  } finally {
    paying.value = false
  }
}

function goMypage() {
  result.value = null
  router.push('/mypage')
}

function closeResultModal() {
  const shouldReturnToPayment = result.value && !result.value.success
  result.value = null
  if (shouldReturnToPayment) paymentModalOpen.value = true
}
</script>

<style scoped>
.payment-view { max-width: 1100px; margin: 0 auto; padding-bottom: 60px; }
.page-title { font-size: 1.6rem; font-weight: 700; margin-bottom: 28px; }
.state { text-align: center; padding: 60px 0; color: #888; }
.state .sub { margin-top: 8px; font-size: 0.9rem; }
.error { color: #cc6666; }
.layout { display: grid; grid-template-columns: 1fr 360px; gap: 28px; align-items: start; }
.items-col { display: flex; flex-direction: column; gap: 24px; }
.section-title { font-size: 1rem; font-weight: 700; color: #ddd; margin-bottom: 10px; }
.item-card { display: flex; align-items: flex-start; gap: 14px; background: #1a1a2e; border: 2px solid transparent; border-radius: 10px; padding: 14px 16px; cursor: pointer; flex-wrap: nowrap; }
.item-card:hover { border-color: #3a3a6a; }
.item-card.selected { border-color: #5599ff; background: #161e32; }
.item-card input[type="checkbox"] { margin-top: 3px; accent-color: #5599ff; width: 16px; height: 16px; flex-shrink: 0; }
.item-info { flex: 1; display: flex; flex-direction: column; gap: 4px; }
.item-info strong { color: #f2f2f6; }
.item-info span { color: #aaa; font-size: 0.84rem; }
.item-amount { color: #e0a820; font-weight: 800; white-space: nowrap; }
.single-pay-btn, .outline-btn { background: #1e2a3e; border: 1px solid #5599ff; color: #5599ff; padding: 7px 10px; border-radius: 6px; cursor: pointer; white-space: nowrap; }
.item-btns { display: flex; flex-direction: column; gap: 6px; flex-shrink: 0; margin-left: auto; }
.cancel-btn { background: rgba(239,68,68,.12); border: 1px solid rgba(239,68,68,.4); color: #fca5a5; padding: 7px 10px; border-radius: 6px; cursor: pointer; white-space: nowrap; }
.cancel-btn:hover { background: rgba(239,68,68,.22); }
.summary-col { background: #12121f; border: 1px solid #2a2a4a; border-radius: 12px; padding: 22px 20px; display: flex; flex-direction: column; gap: 14px; position: sticky; top: 80px; max-height: calc(100vh - 110px); overflow-y: auto; }
.selected-list { max-height: 220px; overflow-y: auto; padding-right: 4px; flex-shrink: 0; }
.summary-row, .result-row { display: flex; justify-content: space-between; gap: 16px; font-size: 0.92rem; color: #ddd; }
.discount span:last-child { color: #58c78f; }
.final { color: #e0a820; font-weight: 800; font-size: 1.08rem; }
.form-row { display: flex; flex-direction: column; gap: 6px; }
.form-row label { color: #aaa; font-size: 0.84rem; }
.form-row small { color: #777; margin-left: 4px; }
select, input { background: #1a1a2e; border: 1px solid #2a2a4a; border-radius: 6px; color: #f0f0f4; padding: 8px 10px; width: 100%; box-sizing: border-box; }
.phone-input { display: flex; align-items: center; background: #1a1a2e; border: 1px solid #2a2a4a; border-radius: 6px; overflow: hidden; }
.phone-input input { border: none; border-left: 1px solid #2a2a4a; border-radius: 0; background: transparent; }
.phone-prefix { flex: 0 0 auto; padding: 8px 12px; color: #e0a820; font-weight: 800; font-size: 0.9rem; }
.point-row { display: flex; gap: 8px; }
.divider { border-top: 1px solid #2a2a4a; margin: 4px 0; }
.pay-btn { background: #e0a820; color: #111; font-weight: 800; border: none; border-radius: 8px; padding: 13px; cursor: pointer; }
.all-btn { background: #4caf85; color: #fff; margin-top: 8px; }
.selected-list { display: flex; flex-direction: column; gap: 8px; }
.selected-item-card { display: flex; align-items: flex-start; gap: 10px; background: #0f0f1e; border: 1px solid #2a2a4a; border-radius: 8px; padding: 10px 12px; }
.sel-info { flex: 1; display: flex; flex-direction: column; gap: 3px; min-width: 0; }
.sel-title { color: #f0f0f4; font-size: 0.88rem; font-weight: 700; }
.sel-sub { color: #888; font-size: 0.78rem; }
.sel-right { display: flex; flex-direction: column; align-items: flex-end; gap: 6px; flex-shrink: 0; }
.sel-amount { color: #e0a820; font-weight: 800; font-size: 0.88rem; white-space: nowrap; }
.sel-pay-btn { background: #1e2a3e; border: 1px solid #5599ff; color: #5599ff; padding: 4px 10px; border-radius: 6px; cursor: pointer; font-size: 0.78rem; white-space: nowrap; }
.sel-pay-btn:hover { background: #253550; }
.sel-del-btn { background: rgba(239,68,68,.12); border: 1px solid rgba(239,68,68,.4); color: #fca5a5; padding: 4px 10px; border-radius: 6px; cursor: pointer; font-size: 0.78rem; white-space: nowrap; }
.sel-del-btn:hover { background: rgba(239,68,68,.25); }
.no-selected { color: #555; font-size: 0.82rem; text-align: center; padding: 10px 0; border: 1px dashed #2a2a4a; border-radius: 8px; }
.guest-notice { color: #888; font-size: 0.82rem; text-align: center; padding: 8px 0; border: 1px dashed #2a2a4a; border-radius: 8px; }
button:disabled { opacity: .5; cursor: default; }
.modal-bg { position: fixed; inset: 0; background: rgba(0,0,0,.72); display: flex; align-items: flex-start; justify-content: center; z-index: 300; padding: 24px 16px; overflow-y: auto; }
.modal { width: min(440px, 100%); background: #1a1a2e; border: 1px solid #2a2a4a; border-radius: 14px; display: flex; flex-direction: column; max-height: 92vh; overflow: hidden; }
.payment-modal { width: min(560px, 100%); }
.modal-body { flex: 1; overflow-y: auto; padding: 28px 28px 0; display: flex; flex-direction: column; gap: 14px; }
.modal-footer { flex-shrink: 0; display: flex; gap: 10px; padding: 16px 28px 20px; border-top: 1px solid #2a2a4a; background: #1a1a2e; flex-wrap: wrap; }
.summary-box { background: #12121f; border: 1px solid #2a2a4a; border-radius: 10px; padding: 14px; display: flex; flex-direction: column; gap: 8px; }
.method-label { font-size: 0.78rem; font-weight: 700; color: #888; letter-spacing: .05em; text-transform: uppercase; margin-bottom: 8px; }
.method-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-bottom: 4px; }
.method-btn { background: #12121f; border: 1px solid #2a2a4a; color: #aaa; border-radius: 8px; padding: 10px 6px; cursor: pointer; font-size: 0.82rem; font-weight: 600; }
.method-btn:hover { border-color: #3a3a6a; color: #ddd; }
.method-btn.active { border-color: #e0a820; color: #e0a820; background: #211c10; }
.pay-form-box { background: #0f0f1e; border: 1px solid #2a2a4a; border-radius: 10px; padding: 16px; margin: 12px 0 4px; display: flex; flex-direction: column; gap: 12px; }
.pay-form-title { font-weight: 700; color: #f5d276; font-size: 0.88rem; padding-bottom: 8px; border-bottom: 1px solid #2a2a4a; }
.form-grid.single { grid-template-columns: 1fr; }
.pay-hint { color: #666; font-size: 0.78rem; margin: 0; }
.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.form-grid label { color: #aaa; font-size: 0.84rem; display: flex; flex-direction: column; gap: 6px; }
.form-error { color: #ff8a8a; font-size: 0.9rem; margin: 0; }
.footer-form-error { flex: 0 0 100%; color: #ff8a8a; background: rgba(239,68,68,.12); border: 1px solid rgba(239,68,68,.35); border-radius: 8px; padding: 10px 12px; margin: 0; font-size: 0.9rem; font-weight: 700; }
.modal-actions { display: flex; gap: 10px; margin-top: 4px; }
.modal-actions button { flex: 1; padding: 11px; border-radius: 8px; cursor: pointer; font-weight: 700; border: none; background: #e0a820; color: #111; }
.modal-actions button.outline { background: transparent; border: 1px solid #555; color: #ddd; }
.modal-footer button { flex: 1; padding: 12px; border-radius: 8px; cursor: pointer; font-weight: 700; border: none; background: #e0a820; color: #111; font-size: 1rem; }
.modal-footer button.outline { background: transparent; border: 1px solid #555; color: #ddd; }
.result-icon { font-size: 2.4rem; text-align: center; }
.success-icon { color: #4caf85; }
.fail-icon { color: #ef4444; }
.result-title { text-align: center; font-size: 1.3rem; font-weight: 800; margin: 0; }
.result-title.success { color: #4caf85; }
.result-title.fail { color: #ef4444; }
.result-msg { text-align: center; color: #fca5a5; font-size: 0.92rem; margin: 0; }
.earn span:last-child { color: #58c78f; font-weight: 700; }
@media (max-width: 760px) {
  .layout { grid-template-columns: 1fr; }
  .summary-col { position: static; }
  .item-card { flex-wrap: wrap; }
  .form-grid { grid-template-columns: 1fr; }
}
</style>
