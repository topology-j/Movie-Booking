<template>
  <div>
    <!-- 검색/필터 -->
    <div class="filter-bar">
      <input v-model="search" placeholder="영화 제목 검색..." class="search-inp" @input="load" />
      <div class="filter-chips">
        <button :class="['chip', { active: !statusFilter }]" @click="statusFilter=''; load()">전체</button>
        <button :class="['chip', { active: statusFilter==='NOW_SHOWING' }]" @click="statusFilter='NOW_SHOWING'; load()">상영중</button>
        <button :class="['chip', { active: statusFilter==='COMING_SOON' }]" @click="statusFilter='COMING_SOON'; load()">개봉예정</button>
      </div>
      <div class="filter-chips">
        <button :class="['chip', { active: !genreFilter }]" @click="genreFilter=null; load()">장르 전체</button>
        <button v-for="g in genres" :key="g.genre_id"
          :class="['chip', { active: genreFilter===g.genre_id }]"
          @click="genreFilter=g.genre_id; load()">{{ g.name }}</button>
      </div>
    </div>

    <div v-if="loading" class="state-msg">불러오는 중...</div>
    <div v-else-if="movies.length===0" class="state-msg">검색 결과가 없습니다.</div>

    <div v-else class="movie-grid">
      <RouterLink v-for="m in movies" :key="m.movie_id" :to="`/movies/${m.movie_id}`" class="movie-card">
        <div class="poster-wrap">
          <img :src="m.poster_url || placeholder" :alt="m.title" class="poster" />
          <span :class="['status-tag', m.status === 'NOW_SHOWING' ? 'now' : 'soon']">
            {{ m.status === 'NOW_SHOWING' ? '상영중' : '개봉예정' }}
          </span>
        </div>
        <div class="movie-info">
          <div class="movie-title">{{ m.title }}</div>
          <div class="movie-meta">{{ m.rating_grade }} · {{ m.runtime }}분</div>
          <div class="movie-genres">{{ m.genres }}</div>
          <div class="movie-rating" v-if="m.avg_rating">
            ★ {{ m.avg_rating }} <span class="review-cnt">({{ m.review_count }})</span>
          </div>
        </div>
      </RouterLink>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import api from "@/api";

const movies      = ref([]);
const genres      = ref([]);
const loading     = ref(false);
const search      = ref("");
const statusFilter = ref("");
const genreFilter  = ref(null);
const placeholder  = "https://via.placeholder.com/300x450/1a1a2e/555?text=No+Image";

async function load() {
  loading.value = true;
  try {
    const params = {};
    if (statusFilter.value) params.status   = statusFilter.value;
    if (genreFilter.value)  params.genre_id = genreFilter.value;
    if (search.value)       params.q        = search.value;
    movies.value = await api.getMovies(params);
  } finally { loading.value = false; }
}

onMounted(async () => {
  genres.value = await api.getGenres();
  await load();
});
</script>

<style scoped>
.filter-bar { display: flex; flex-direction: column; gap: 12px; margin-bottom: 28px; }
.search-inp { background: #1e1e35; border: 1px solid #3a3a5a; color: #e8e8f0; border-radius: 8px; padding: 10px 16px; font-size: 0.95rem; width: 320px; }
.search-inp:focus { outline: none; border-color: #e0a820; }
.filter-chips { display: flex; flex-wrap: wrap; gap: 8px; }
.chip { background: #1a1a2e; border: 1px solid #2a2a4a; color: #888; padding: 5px 14px; border-radius: 20px; cursor: pointer; font-size: 0.82rem; transition: all .2s; }
.chip:hover  { border-color: #555; color: #ccc; }
.chip.active { background: #e0a820; border-color: #e0a820; color: #000; font-weight: 600; }

.movie-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(180px,1fr)); gap: 20px; }
.movie-card { background: #14142a; border: 1px solid #2a2a4a; border-radius: 12px; overflow: hidden; transition: transform .2s, border-color .2s; }
.movie-card:hover { transform: translateY(-4px); border-color: #e0a820; }

.poster-wrap { position: relative; }
.poster { width: 100%; aspect-ratio: 2/3; object-fit: cover; display: block; background: #1a1a2e; }
.status-tag { position: absolute; top: 8px; left: 8px; font-size: 0.7rem; padding: 2px 8px; border-radius: 10px; font-weight: 600; }
.status-tag.now  { background: #1a3a1a; color: #4caf85; }
.status-tag.soon { background: #2a1a3a; color: #aa88ff; }

.movie-info   { padding: 12px; }
.movie-title  { font-weight: 600; font-size: 0.95rem; margin-bottom: 4px; }
.movie-meta   { font-size: 0.78rem; color: #888; margin-bottom: 4px; }
.movie-genres { font-size: 0.75rem; color: #666; margin-bottom: 6px; }
.movie-rating { font-size: 0.82rem; color: #e0a820; }
.review-cnt   { color: #666; }
.state-msg    { text-align: center; color: #555; padding: 80px; }
</style>
