import { defineStore } from "pinia";
import { ref, computed } from "vue";

export const useAuthStore = defineStore("auth", () => {
  const user = ref(JSON.parse(localStorage.getItem("cinema_user") || "null"));
  const guestId = ref(localStorage.getItem("cinema_guest_id") || createGuestId());

  const isLoggedIn  = computed(() => !!user.value);
  const isAdmin     = computed(() => user.value?.role === "ADMIN");
  const isGuest     = computed(() => !!user.value?.is_guest);
  const userId      = computed(() => user.value?.user_id);
  const pointBalance = computed(() => user.value?.point_balance ?? 0);
  const orderIdentity = computed(() => ({
    user_id: userId.value || null,
    guest_id: userId.value ? null : guestId.value,
  }));

  function createGuestId() {
    const id = `guest_${Date.now()}_${Math.random().toString(36).slice(2, 10)}`;
    localStorage.setItem("cinema_guest_id", id);
    return id;
  }

  function setUser(data) {
    user.value = data;
    localStorage.setItem("cinema_user", JSON.stringify(data));
  }

  function updatePointBalance(newBalance) {
    if (user.value) {
      user.value.point_balance = newBalance;
      localStorage.setItem("cinema_user", JSON.stringify(user.value));
    }
  }

  function logout() {
    user.value = null;
    localStorage.removeItem("cinema_user");
  }

  return { user, guestId, isLoggedIn, isAdmin, isGuest, userId, pointBalance, orderIdentity, setUser, updatePointBalance, logout };
});
