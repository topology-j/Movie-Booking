import { createRouter, createWebHistory } from "vue-router";
import { useAuthStore } from "@/stores/auth";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/",          name: "home",       component: () => import("@/views/HomeView.vue") },
    { path: "/login",     name: "login",      component: () => import("@/views/LoginView.vue") },
    { path: "/movies/:id",name: "movie",      component: () => import("@/views/MovieDetailView.vue") },
    { path: "/reserve/:screeningId", name: "reserve", component: () => import("@/views/ReservationView.vue") },
    { path: "/activities",name: "activities", component: () => import("@/views/ActivityView.vue") },
    { path: "/concession",name: "concession", component: () => import("@/views/ConcessionView.vue") },
    { path: "/payment",   name: "payment",    component: () => import("@/views/PaymentView.vue") },
    { path: "/admin",     name: "admin",      component: () => import("@/views/AdminView.vue"), meta: { requiresAuth: true, requiresAdmin: true } },
    { path: "/mypage",    name: "mypage",     component: () => import("@/views/MyPageView.vue"), meta: { requiresAuth: true } },
  ],
});

router.beforeEach((to) => {
  const auth = useAuthStore();
  if (to.meta.requiresAuth && !auth.isLoggedIn) return { name: "login" };
  if (to.meta.requiresAdmin && !auth.isAdmin) return { name: "home" };
  if (to.name === "login" && auth.isLoggedIn)   return { name: "home" };
  return true;
});

export default router;
