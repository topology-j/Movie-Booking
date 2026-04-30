<template>
  <div v-if="movie">
    <!-- 헤더 -->
    <div class="detail-header">
      <img :src="movie.poster_url" :alt="movie.title" class="poster" />
      <div class="header-info">
        <div class="rating-grade">{{ movie.rating_grade }}</div>
        <h1>{{ movie.title }}</h1>
        <p class="original">{{ movie.original_title }}</p>
        <div class="tags">
          <span v-for="g in movie.genres" :key="g.genre_id" class="tag">{{ g.name }}</span>
        </div>
        <div class="meta-row">
          <span>{{ movie.country }}</span>
          <span>{{ movie.runtime }}분</span>
          <span>{{ movie.release_date }} 개봉</span>
        </div>
        <div class="avg-rating" v-if="movie.avg_rating">
          ★ {{ movie.avg_rating }} <span class="rcnt">({{ movie.review_count }}개 리뷰)</span>
        </div>
        <div class="action-row">
          <button class="book-btn" @click="goBook" v-if="movie.status==='NOW_SHOWING'">예매하기</button>
          <button class="wish-btn" @click="toggleWish">{{ isWished ? '♥ 찜 취소' : '♡ 찜' }}</button>
        </div>
      </div>
    </div>

    <!-- 시놉시스 -->
    <section class="section">
      <h2>줄거리</h2>
      <p class="synopsis">{{ movie.synopsis }}</p>
    </section>

    <!-- 출연/감독 -->
    <section class="section" v-if="movie.cast?.length">
      <h2>출연/감독</h2>
      <div class="cast-list">
        <div v-for="p in movie.cast" :key="p.name" class="cast-card">
          <div class="cast-avatar">{{ p.name[0] }}</div>
          <div class="cast-name">{{ p.name }}</div>
          <div class="cast-role">{{ p.role === 'DIRECTOR' ? '감독' : p.character_name || '배우' }}</div>
        </div>
      </div>
    </section>

    <!-- 상영 일정 -->
    <section class="section" v-if="movie.status==='NOW_SHOWING'">
      <h2>상영 일정</h2>
      <div class="date-row">
        <button v-for="d in dates" :key="d" :class="['date-btn', { active: selDate===d }]" @click="selDate=d; loadScreenings()">
          {{ fmtDate(d) }}
        </button>
      </div>
      <div v-if="screenings.length===0" class="empty">선택한 날짜에 상영 일정이 없습니다.</div>
      <div class="screening-list">
        <div v-for="s in screenings" :key="s.screening_id" class="screening-card" @click="goReserve(s)">
          <div class="time-row">
            <span class="stime">{{ s.start_time }}</span>
            <span class="etime">~ {{ s.end_time }}</span>
          </div>
          <div class="theater-name">{{ s.cinema_name }} · {{ s.theater_name }}</div>
          <div class="seat-info">잔여 {{ s.total_seats - s.reserved_count }}석 / {{ s.total_seats }}석</div>
          <div class="price-tag">{{ s.price?.toLocaleString() }}원~</div>
        </div>
      </div>
    </section>

    <!-- 리뷰 -->
    <section class="section">
      <h2>관람 후기</h2>

      <div v-if="auth.isLoggedIn" class="review-form">
        <div class="star-row">
          <span v-for="n in 10" :key="n" :class="['star', { active: n <= reviewForm.rating }]" @click="reviewForm.rating=n">★</span>
          <span class="star-label">{{ reviewForm.rating }}점</span>
        </div>
        <textarea v-model="reviewForm.content" placeholder="관람 후기를 작성해 주세요..." class="review-inp"></textarea>
        <button class="submit-btn" @click="submitReview" :disabled="!reviewForm.content || !reviewForm.rating">등록</button>
      </div>

      <div v-if="movie.reviews?.length===0" class="empty">아직 후기가 없습니다.</div>
      <div class="review-list">
        <div v-for="r in movie.reviews" :key="r.review_id" class="review-card">
          <div class="review-header">
            <span class="reviewer">{{ r.user_name }}</span>
            <span class="review-rating">★ {{ r.rating }}</span>
            <span class="review-date">{{ r.created_at?.slice(0,10) }}</span>
          </div>
          <p class="review-content">{{ r.content }}</p>
        </div>
      </div>
    </section>
  </div>
  <div v-else class="state-msg">불러오는 중...</div>
</template>

<script setup>
import { ref, onMounted, computed } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useAuthStore } from "@/stores/auth";
import api from "@/api";

const route   = useRoute();
const router  = useRouter();
const auth    = useAuthStore();
const movie   = ref(null);
const screenings = ref([]);
const allScreenings = ref([]);
const wishlist   = ref([]);
const selDate    = ref("");
const reviewForm = ref({ rating: 0, content: "" });

const isWished = computed(() => wishlist.value.some(m => m.movie_id === movie.value?.movie_id));

const dates = computed(() => [...new Set(allScreenings.value.map(s => s.screening_date))].sort());

function fmtDate(d) {
  const dt = new Date(d);
  const days = ["일","월","화","수","목","금","토"];
  return `${dt.getMonth()+1}/${dt.getDate()}(${days[dt.getDay()]})`;
}

async function loadScreenings() {
  if (!selDate.value) {
    screenings.value = allScreenings.value;
    return;
  }
  screenings.value = allScreenings.value.filter(s => s.screening_date === selDate.value);
}

function goBook()        { if (!selDate.value && dates.value.length) selDate.value = dates.value[0]; loadScreenings(); }
function goReserve(s)    { router.push(`/reserve/${s.screening_id}`); }

async function toggleWish() {
  if (!auth.isLoggedIn) { router.push("/login"); return; }
  const res = await api.toggleWishlist({ user_id: auth.userId, movie_id: movie.value.movie_id });
  if (res.action === "added") wishlist.value.push(movie.value);
  else wishlist.value = wishlist.value.filter(m => m.movie_id !== movie.value.movie_id);
}

async function submitReview() {
  await api.createReview(route.params.id, { user_id: auth.userId, rating: reviewForm.value.rating, content: reviewForm.value.content });
  reviewForm.value = { rating: 0, content: "" };
  movie.value = await api.getMovie(route.params.id);
}

onMounted(async () => {
  movie.value = await api.getMovie(route.params.id);
  allScreenings.value = await api.getScreenings(route.params.id);
  selDate.value = dates.value[0] || "";
  await loadScreenings();
  if (auth.isLoggedIn) wishlist.value = await api.getWishlist(auth.userId);
});
</script>

<style scoped>
.detail-header { display: flex; gap: 32px; margin-bottom: 40px; }
.poster { width: 220px; border-radius: 12px; object-fit: cover; aspect-ratio: 2/3; flex-shrink: 0; }
.header-info { flex: 1; display: flex; flex-direction: column; gap: 10px; }
.rating-grade { display: inline-block; background: #2a1a1a; color: #cc8888; border: 1px solid #cc8888; padding: 2px 8px; border-radius: 4px; font-size: 0.75rem; width: fit-content; }
h1 { font-size: 1.8rem; color: #e8e8f0; }
.original { color: #666; font-size: 0.9rem; }
.tags { display: flex; gap: 6px; flex-wrap: wrap; }
.tag { background: #1e2a3e; color: #5599ff; padding: 3px 10px; border-radius: 12px; font-size: 0.78rem; }
.meta-row { display: flex; gap: 16px; color: #888; font-size: 0.85rem; }
.avg-rating { color: #e0a820; font-size: 1.1rem; }
.rcnt { color: #666; font-size: 0.85rem; }
.action-row { display: flex; gap: 12px; margin-top: 8px; }
.book-btn { background: linear-gradient(135deg,#e0a820,#c48b00); color: #000; border: none; padding: 12px 32px; border-radius: 8px; font-weight: 700; cursor: pointer; font-size: 1rem; }
.wish-btn { background: none; border: 1px solid #444; color: #aaa; padding: 12px 20px; border-radius: 8px; cursor: pointer; transition: all .2s; }
.wish-btn:hover { border-color: #e0a820; color: #e0a820; }

.section { margin-bottom: 40px; }
.section h2 { font-size: 1.1rem; color: #e8e8f0; margin-bottom: 16px; padding-bottom: 8px; border-bottom: 1px solid #2a2a4a; }
.synopsis { color: #aaa; line-height: 1.7; font-size: 0.95rem; }

.cast-list { display: flex; gap: 16px; flex-wrap: wrap; }
.cast-card { text-align: center; width: 80px; }
.cast-avatar { width: 56px; height: 56px; background: #1e2a3e; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 1.3rem; margin: 0 auto 6px; color: #5599ff; }
.cast-name { font-size: 0.8rem; font-weight: 600; }
.cast-role { font-size: 0.72rem; color: #666; }

.date-row { display: flex; gap: 8px; margin-bottom: 16px; flex-wrap: wrap; }
.date-btn { background: #1a1a2e; border: 1px solid #2a2a4a; color: #888; padding: 7px 14px; border-radius: 8px; cursor: pointer; font-size: 0.85rem; }
.date-btn.active { background: #e0a820; border-color: #e0a820; color: #000; font-weight: 600; }

.screening-list { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px,1fr)); gap: 12px; }
.screening-card { background: #14142a; border: 1px solid #2a2a4a; border-radius: 10px; padding: 16px; cursor: pointer; transition: border-color .2s; }
.screening-card:hover { border-color: #e0a820; }
.time-row { display: flex; align-items: baseline; gap: 6px; margin-bottom: 6px; }
.stime { font-size: 1.2rem; font-weight: 700; color: #e8e8f0; }
.etime { font-size: 0.85rem; color: #666; }
.theater-name { font-size: 0.82rem; color: #888; margin-bottom: 4px; }
.seat-info { font-size: 0.8rem; color: #5599ff; margin-bottom: 4px; }
.price-tag { font-size: 0.9rem; color: #e0a820; font-weight: 600; }

.review-form { background: #14142a; border: 1px solid #2a2a4a; border-radius: 10px; padding: 20px; margin-bottom: 20px; }
.star-row { display: flex; align-items: center; gap: 4px; margin-bottom: 12px; }
.star { font-size: 1.3rem; color: #333; cursor: pointer; transition: color .1s; }
.star.active { color: #e0a820; }
.star-label { margin-left: 8px; color: #e0a820; font-weight: 600; }
.review-inp { width: 100%; background: #1e1e35; border: 1px solid #3a3a5a; color: #e8e8f0; border-radius: 8px; padding: 10px; font-size: 0.9rem; resize: vertical; min-height: 80px; margin-bottom: 10px; }
.submit-btn { background: #e0a820; border: none; color: #000; padding: 8px 20px; border-radius: 6px; font-weight: 600; cursor: pointer; }
.submit-btn:disabled { opacity: .5; cursor: default; }

.review-list { display: flex; flex-direction: column; gap: 12px; }
.review-card { background: #14142a; border: 1px solid #2a2a4a; border-radius: 10px; padding: 16px; }
.review-header { display: flex; align-items: center; gap: 12px; margin-bottom: 8px; }
.reviewer { font-weight: 600; }
.review-rating { color: #e0a820; font-size: 0.9rem; }
.review-date { color: #555; font-size: 0.8rem; margin-left: auto; }
.review-content { color: #aaa; font-size: 0.9rem; line-height: 1.5; }

.empty { color: #555; padding: 24px; text-align: center; }
.state-msg { text-align: center; color: #555; padding: 80px; }
</style>
