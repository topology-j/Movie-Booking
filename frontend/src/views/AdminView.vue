<template>
  <div class="admin-view">
    <div class="head">
      <h1>관리</h1>
      <div class="head-actions">
        <div class="tabs">
          <button v-for="t in tabs" :key="t.key" :class="{ active: tab === t.key }" @click="switchTab(t.key)">{{ t.label }}</button>
        </div>
        <button type="button" class="add-new" @click="resetForm">{{ addButtonLabel }}</button>
      </div>
    </div>

    <form class="edit-panel" @submit.prevent="save">
      <h2>{{ editingId ? '수정' : addButtonLabel }}</h2>

      <template v-if="tab === 'movies'">
        <label>영화명<input v-model="form.title" required /></label>
        <label>상영시간(분)<input v-model.number="form.runtime" type="number" min="0" /></label>
        <label>관람등급<input v-model="form.rating_grade" /></label>
        <label>줄거리 / 소개글<textarea v-model="form.synopsis"></textarea></label>
        <label>포스터 URL<input v-model="form.poster_url" /></label>
        <label>개봉일<input v-model="form.release_date" type="date" /></label>
        <label>원제목<input v-model="form.original_title" /></label>
        <label>감독<input v-model="form.directors" placeholder="여러 명은 쉼표로 구분" /></label>
        <label>배우<input v-model="form.actors" placeholder="여러 명은 쉼표로 구분" /></label>
        <label>국가<input v-model="form.country" /></label>
        <label>종영일<input v-model="form.end_date" type="date" /></label>
        <select v-model="form.status">
          <option value="NOW_SHOWING">상영중</option>
          <option value="COMING_SOON">개봉예정</option>
          <option value="INACTIVE">숨김</option>
        </select>
      </template>

      <template v-else-if="tab === 'activities'">
        <input v-model="form.name" placeholder="액티비티명" required />
        <input v-model="form.type" placeholder="유형" />
        <input v-model.number="form.duration" type="number" min="0" placeholder="소요시간(분)" />
        <input v-model.number="form.base_price" type="number" min="0" placeholder="가격" />
        <select v-model="form.status">
          <option value="ACTIVE">운영중</option>
          <option value="INACTIVE">숨김</option>
        </select>
        <input v-model="form.image_url" placeholder="이미지 URL" />
        <textarea v-model="form.description" placeholder="설명"></textarea>
      </template>

      <template v-else>
        <input v-model="form.name" placeholder="상품명" required />
        <select v-model="form.category">
          <option value="FOOD">FOOD</option>
          <option value="DRINK">DRINK</option>
          <option value="SNACK">SNACK</option>
          <option value="SET">SET</option>
        </select>
        <input v-model.number="form.price" type="number" min="0" placeholder="가격" />
        <input v-model.number="form.brand_id" type="number" min="1" placeholder="브랜드 ID" />
        <select v-model.number="form.is_active">
          <option :value="1">판매중</option>
          <option :value="0">숨김</option>
        </select>
        <input v-model="form.image_url" placeholder="이미지 URL" />
        <textarea v-model="form.description" placeholder="설명"></textarea>
      </template>

      <p v-if="message" class="message">{{ message }}</p>
      <div class="actions">
        <button type="submit" :disabled="saving">{{ saving ? '저장 중...' : (editingId ? '수정' : '추가') }}</button>
        <button type="button" class="ghost" @click="resetForm">초기화</button>
      </div>
    </form>

    <section v-if="tab === 'movies'" class="slot-panel">
      <div class="slot-head">
        <h2>상영관 / 상영시간</h2>
        <button type="button" class="ghost-btn" @click="resetScreeningForm">새 상영시간</button>
      </div>

      <form class="slot-form" @submit.prevent="saveScreening">
        <select v-model.number="screeningForm.theater_id" required>
          <option :value="0">상영관 선택</option>
          <option v-for="t in theaters" :key="t.theater_id" :value="t.theater_id">
            {{ t.cinema_name }} {{ t.name }}
          </option>
        </select>
        <input v-model="screeningForm.screening_date" type="date" required />
        <input v-model="screeningForm.start_time" type="time" required />
        <input v-model="screeningForm.end_time" type="time" required />
        <input v-model.number="screeningForm.price" type="number" min="1" placeholder="가격" required />
        <button type="submit" :disabled="screeningSaving">{{ screeningSaving ? '저장 중...' : (editingScreeningId ? '상영시간 수정' : '상영시간 추가') }}</button>
      </form>

      <p v-if="screeningMessage" class="message">{{ screeningMessage }}</p>
      <div v-if="screeningLoading" class="state compact">상영시간을 불러오는 중...</div>
      <div v-else-if="movieScreenings.length === 0" class="state compact">등록된 상영시간이 없습니다.</div>
      <div v-else class="slot-list">
        <div v-for="screening in movieScreenings" :key="screening.local_id || screening.screening_id" class="slot-row">
          <div class="info">
            <strong>{{ screening.screening_date }} {{ screening.start_time }} ~ {{ screening.end_time }}</strong>
            <span>{{ screeningLabel(screening) }} · {{ Number(screening.price || 0).toLocaleString() }}원</span>
          </div>
          <div class="row-actions">
            <button type="button" @click="editScreening(screening)">수정</button>
            <button type="button" class="danger" @click="removeScreening(screening)">삭제</button>
          </div>
        </div>
      </div>
    </section>

    <section v-if="tab === 'activities'" class="slot-panel">
      <div class="slot-head">
        <h2>시간대 관리</h2>
        <button type="button" class="ghost-btn" @click="resetSlotForm">새 시간대</button>
      </div>

      <form class="slot-form" @submit.prevent="saveSlot">
        <input v-model="slotForm.use_date" type="date" required />
        <input v-model="slotForm.start_time" type="time" required />
        <input v-model="slotForm.end_time" type="time" required />
        <input v-model.number="slotForm.max_capacity" type="number" min="1" placeholder="정원" required />
        <button type="submit" :disabled="slotSaving">{{ slotSaving ? '저장 중...' : (editingSlotId ? '시간대 수정' : '시간대 추가') }}</button>
      </form>

      <p v-if="slotMessage" class="message">{{ slotMessage }}</p>
      <div v-if="slotLoading" class="state compact">시간대를 불러오는 중...</div>
      <div v-else-if="slots.length === 0" class="state compact">등록된 시간대가 없습니다.</div>
      <div v-else class="slot-list">
        <div v-for="slot in slots" :key="slot.slot_id" class="slot-row">
          <div class="info">
            <strong>{{ slot.use_date }} {{ slot.start_time }} ~ {{ slot.end_time }}</strong>
            <span>정원 {{ slot.max_capacity }}명 · 예약 {{ slot.reserved_count || 0 }}명</span>
          </div>
          <div class="row-actions">
            <button type="button" @click="editSlot(slot)">수정</button>
            <button type="button" class="danger" @click="removeSlot(slot)">삭제</button>
          </div>
        </div>
      </div>
    </section>

    <div class="list">
      <div v-if="loading" class="state">불러오는 중...</div>
      <div v-else-if="items.length === 0" class="state">항목이 없습니다.</div>
      <div v-for="item in items" :key="rowId(item)" class="row">
        <div class="info">
          <strong>{{ rowTitle(item) }}</strong>
          <span>{{ rowMeta(item) }}</span>
        </div>
        <div class="row-actions">
          <button @click="edit(item)">수정</button>
          <button class="danger" @click="remove(item)">삭제</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, onMounted } from "vue";
import { useAuthStore } from "@/stores/auth";
import api from "@/api";

const auth = useAuthStore();
const tabs = [
  { key: "movies", label: "영화" },
  { key: "activities", label: "액티비티" },
  { key: "products", label: "먹거리" },
];

const tab = ref("movies");
const items = ref([]);
const form = ref({});
const editingId = ref(null);
const loading = ref(false);
const saving = ref(false);
const message = ref("");
const slots = ref([]);
const slotForm = ref({});
const editingSlotId = ref(null);
const slotLoading = ref(false);
const slotSaving = ref(false);
const slotMessage = ref("");
const theaters = ref([]);
const movieScreenings = ref([]);
const screeningForm = ref({});
const editingScreeningId = ref(null);
const screeningLoading = ref(false);
const screeningSaving = ref(false);
const screeningMessage = ref("");
let localSeq = 1;

const addButtonLabel = computed(() => {
  if (tab.value === "movies") return "새 영화 추가";
  if (tab.value === "activities") return "새 액티비티 추가";
  return "새 먹거리 추가";
});

function basePayload() {
  return { admin_user_id: auth.userId };
}

function blankForm() {
  if (tab.value === "movies") {
    return { title: "", original_title: "", country: "한국", runtime: 0, release_date: "", end_date: "", synopsis: "", poster_url: "", rating_grade: "전체", directors: "", actors: "", status: "NOW_SHOWING" };
  }
  if (tab.value === "activities") {
    return { name: "", type: "", description: "", duration: 0, base_price: 0, image_url: "", status: "ACTIVE" };
  }
  return { brand_id: 1, name: "", category: "FOOD", price: 0, image_url: "", description: "", is_active: 1 };
}

function blankSlotForm() {
  return { use_date: "", start_time: "", end_time: "", max_capacity: 10 };
}

function blankScreeningForm() {
  return { theater_id: theaters.value[0]?.theater_id || 0, screening_date: "", start_time: "", end_time: "", price: 14000 };
}

function rowId(item) {
  return item.movie_id || item.activity_id || item.product_id;
}
function rowTitle(item) {
  return item.title || item.name;
}
function rowMeta(item) {
  if (tab.value === "movies") return `${item.status} · ${item.rating_grade || ''} · ${item.runtime || 0}분`;
  if (tab.value === "activities") return `${item.status} · ${item.type || ''} · ${Number(item.base_price || 0).toLocaleString()}원`;
  return `${item.is_active ? '판매중' : '숨김'} · ${item.category} · ${Number(item.price || 0).toLocaleString()}원`;
}

async function load() {
  loading.value = true;
  try {
    if (tab.value === "movies") items.value = await api.getAdminMovies(auth.userId);
    else if (tab.value === "activities") items.value = await api.getAdminActivities(auth.userId);
    else items.value = await api.getAdminProducts(auth.userId);
  } finally {
    loading.value = false;
  }
}

function switchTab(next) {
  tab.value = next;
  resetForm();
  load();
}

function resetForm() {
  editingId.value = null;
  form.value = blankForm();
  message.value = "";
  slots.value = [];
  movieScreenings.value = [];
  resetSlotForm();
  resetScreeningForm();
}

function resetSlotForm() {
  editingSlotId.value = null;
  slotForm.value = blankSlotForm();
  slotMessage.value = "";
}

function resetScreeningForm() {
  editingScreeningId.value = null;
  screeningForm.value = blankScreeningForm();
  screeningMessage.value = "";
}

function edit(item) {
  editingId.value = rowId(item);
  form.value = { ...blankForm(), ...item };
  message.value = "";
  resetSlotForm();
  resetScreeningForm();
  if (tab.value === "activities") loadSlots(item.activity_id);
  if (tab.value === "movies") loadScreenings(item.movie_id);
}

async function save() {
  saving.value = true;
  message.value = "";
  const payload = { ...form.value, ...basePayload() };
  try {
    if (tab.value === "movies") {
      if (editingId.value) {
        await api.updateMovie(editingId.value, payload);
      } else {
        const saved = await api.createMovie({ ...payload, screenings: movieScreenings.value });
        if (saved.movie_id) {
          editingId.value = saved.movie_id;
          form.value = { ...blankForm(), ...payload };
          await loadScreenings(saved.movie_id);
        }
      }
    } else if (tab.value === "activities") {
      const saved = editingId.value ? await api.updateActivity(editingId.value, payload) : await api.createActivity({ ...payload, slots: slots.value });
      if (!editingId.value && saved.activity_id) {
        editingId.value = saved.activity_id;
        form.value = { ...blankForm(), ...payload };
        await loadSlots(saved.activity_id);
      }
    } else {
      editingId.value ? await api.updateProduct(editingId.value, payload) : await api.createProduct(payload);
    }
    if (!["activities", "movies"].includes(tab.value) || !editingId.value) resetForm();
    await load();
    message.value = "저장되었습니다.";
  } catch (e) {
    message.value = e.message;
  } finally {
    saving.value = false;
  }
}

async function remove(item) {
  if (!confirm(`${rowTitle(item)} 항목을 삭제할까요?`)) return;
  const payload = basePayload();
  message.value = "";
  try {
    if (tab.value === "movies") await api.deleteMovie(item.movie_id, payload);
    else if (tab.value === "activities") await api.deleteActivity(item.activity_id, payload);
    else await api.deleteProduct(item.product_id, payload);
    resetForm();
    message.value = "삭제되었습니다.";
    await load();
  } catch (e) {
    message.value = e.message;
  }
}

async function loadSlots(activityId = editingId.value) {
  if (!activityId) return;
  slotLoading.value = true;
  try {
    slots.value = await api.getAdminActivitySlots(activityId, auth.userId);
  } finally {
    slotLoading.value = false;
  }
}

async function loadScreenings(movieId = editingId.value) {
  if (!movieId) return;
  screeningLoading.value = true;
  try {
    movieScreenings.value = await api.getAdminMovieScreenings(movieId, auth.userId);
  } finally {
    screeningLoading.value = false;
  }
}

function editSlot(slot) {
  editingSlotId.value = slot.slot_id;
  slotForm.value = {
    use_date: slot.use_date,
    start_time: String(slot.start_time || "").slice(0, 5),
    end_time: String(slot.end_time || "").slice(0, 5),
    max_capacity: slot.max_capacity,
  };
  slotMessage.value = "";
}

async function saveSlot() {
  if (!editingId.value) {
    const slot = { ...slotForm.value, local_id: `slot-${localSeq++}` };
    slots.value = editingSlotId.value
      ? slots.value.map(s => s.local_id === editingSlotId.value ? { ...slot, local_id: editingSlotId.value } : s)
      : [...slots.value, slot];
    resetSlotForm();
    slotMessage.value = "시간대가 추가되었습니다.";
    return;
  }
  slotSaving.value = true;
  slotMessage.value = "";
  const payload = { ...slotForm.value, ...basePayload() };
  try {
    editingSlotId.value
      ? await api.updateActivitySlot(editingSlotId.value, payload)
      : await api.createActivitySlot(editingId.value, payload);
    resetSlotForm();
    await loadSlots();
    slotMessage.value = "시간대가 저장되었습니다.";
  } catch (e) {
    slotMessage.value = e.message;
  } finally {
    slotSaving.value = false;
  }
}

async function removeSlot(slot) {
  if (!confirm(`${slot.use_date} ${slot.start_time} 시간대를 삭제할까요?`)) return;
  slotMessage.value = "";
  if (slot.local_id) {
    slots.value = slots.value.filter(s => s.local_id !== slot.local_id);
    slotMessage.value = "시간대가 삭제되었습니다.";
    return;
  }
  try {
    await api.deleteActivitySlot(slot.slot_id, basePayload());
    await loadSlots();
    slotMessage.value = "시간대가 삭제되었습니다.";
  } catch (e) {
    slotMessage.value = e.message;
  }
}

function screeningLabel(screening) {
  if (screening.theater_name) return `${screening.cinema_name || ""} ${screening.theater_name}`.trim();
  const theater = theaters.value.find(t => t.theater_id === Number(screening.theater_id));
  return theater ? `${theater.cinema_name} ${theater.name}` : "상영관";
}

function editScreening(screening) {
  editingScreeningId.value = screening.screening_id || screening.local_id;
  screeningForm.value = {
    theater_id: Number(screening.theater_id || 0),
    screening_date: screening.screening_date,
    start_time: String(screening.start_time || "").slice(0, 5),
    end_time: String(screening.end_time || "").slice(0, 5),
    price: screening.price,
  };
  screeningMessage.value = "";
}

async function saveScreening() {
  screeningSaving.value = true;
  screeningMessage.value = "";
  const payload = { ...screeningForm.value, ...basePayload() };
  try {
    if (!editingId.value) {
      const screening = { ...screeningForm.value, local_id: `screening-${localSeq++}` };
      movieScreenings.value = editingScreeningId.value
        ? movieScreenings.value.map(s => s.local_id === editingScreeningId.value ? { ...screening, local_id: editingScreeningId.value } : s)
        : [...movieScreenings.value, screening];
      resetScreeningForm();
      screeningMessage.value = "상영시간이 추가되었습니다.";
      return;
    }
    editingScreeningId.value
      ? await api.updateMovieScreening(editingScreeningId.value, payload)
      : await api.createMovieScreening(editingId.value, payload);
    resetScreeningForm();
    await loadScreenings();
    screeningMessage.value = "상영시간이 저장되었습니다.";
  } catch (e) {
    screeningMessage.value = e.message;
  } finally {
    screeningSaving.value = false;
  }
}

async function removeScreening(screening) {
  if (!confirm(`${screening.screening_date} ${screening.start_time} 상영시간을 삭제할까요?`)) return;
  screeningMessage.value = "";
  if (screening.local_id) {
    movieScreenings.value = movieScreenings.value.filter(s => s.local_id !== screening.local_id);
    screeningMessage.value = "상영시간이 삭제되었습니다.";
    return;
  }
  try {
    await api.deleteMovieScreening(screening.screening_id, basePayload());
    await loadScreenings();
    screeningMessage.value = "상영시간이 삭제되었습니다.";
  } catch (e) {
    screeningMessage.value = e.message;
  }
}

onMounted(async () => {
  theaters.value = await api.getAdminTheaters(auth.userId);
  resetForm();
  load();
});
</script>

<style scoped>
.admin-view { display: grid; grid-template-columns: 360px 1fr; gap: 24px; align-items: start; }
.head { grid-column: 1 / -1; display: flex; justify-content: space-between; align-items: center; gap: 16px; }
h1 { font-size: 1.5rem; }
.head-actions { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; justify-content: flex-end; }
.tabs { display: flex; gap: 8px; }
.tabs button, .actions button, .row-actions button, .add-new { border: 1px solid #2a2a4a; background: #1a1a2e; color: #ddd; border-radius: 7px; padding: 8px 12px; cursor: pointer; }
.tabs button.active, .actions button:first-child, .add-new { background: #e0a820; color: #111; border-color: #e0a820; font-weight: 800; }
.edit-panel, .slot-panel, .list { background: #12121f; border: 1px solid #2a2a4a; border-radius: 10px; padding: 18px; }
.edit-panel { display: flex; flex-direction: column; gap: 10px; position: sticky; top: 80px; }
.slot-panel { display: flex; flex-direction: column; gap: 10px; }
.list { grid-column: 2; grid-row: 2 / span 2; }
h2 { font-size: 1rem; margin-bottom: 4px; }
input, select, textarea { width: 100%; background: #1a1a2e; color: #f0f0f4; border: 1px solid #2a2a4a; border-radius: 6px; padding: 9px 10px; }
textarea { min-height: 82px; resize: vertical; }
.actions { display: flex; gap: 8px; }
.actions button { flex: 1; }
.actions .ghost { background: transparent; color: #aaa; }
.message { color: #e0a820; font-size: 0.85rem; }
.list { display: flex; flex-direction: column; gap: 10px; }
.row { display: flex; justify-content: space-between; align-items: center; gap: 16px; background: #1a1a2e; border: 1px solid #2a2a4a; border-radius: 8px; padding: 12px 14px; }
.slot-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.slot-form { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.slot-form button { grid-column: 1 / -1; border: 1px solid #e0a820; background: #e0a820; color: #111; border-radius: 7px; padding: 9px 12px; font-weight: 800; cursor: pointer; }
.ghost-btn { border: 1px solid #2a2a4a; background: transparent; color: #aaa; border-radius: 7px; padding: 7px 10px; cursor: pointer; }
.slot-list { display: flex; flex-direction: column; gap: 8px; }
.slot-row { display: flex; justify-content: space-between; align-items: center; gap: 10px; background: #1a1a2e; border: 1px solid #2a2a4a; border-radius: 8px; padding: 10px 12px; }
.info { display: flex; flex-direction: column; gap: 4px; min-width: 0; }
.info strong { color: #f3f3f6; }
.info span { color: #888; font-size: 0.84rem; }
.row-actions { display: flex; gap: 8px; flex-shrink: 0; }
.row-actions .danger { border-color: rgba(239,68,68,.45); color: #fca5a5; }
.state { color: #777; text-align: center; padding: 40px 0; }
.state.compact { padding: 16px 0; }
@media (max-width: 800px) { .admin-view { grid-template-columns: 1fr; } .edit-panel { position: static; } .head { align-items: flex-start; flex-direction: column; } .list { grid-column: auto; grid-row: auto; } .slot-form { grid-template-columns: 1fr; } }
</style>
