const BASE = "http://127.0.0.1:8002";

async function api(path, opts = {}) {
  const res  = await fetch(BASE + path, { headers: { "Content-Type": "application/json" }, ...opts });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || "요청 실패");
  return data;
}

const get  = (path)         => api(path);
const post = (path, body)   => api(path, { method: "POST",  body: JSON.stringify(body) });
const patch = (path, body)  => api(path, { method: "PATCH", body: JSON.stringify(body) });
const del = (path, body)    => api(path, { method: "DELETE", body: JSON.stringify(body) });

export default {
  // auth
  login:      (body) => post("/auth/login", body),
  register:   (body) => post("/auth/register", body),
  guestLogin: (body) => post("/auth/guest", body),

  // movies
  getMovies:    (params = {}) => get("/movies?" + new URLSearchParams(params)),
  getAdminMovies: (adminUserId) => get(`/admin/movies?admin_user_id=${adminUserId}`),
  createMovie:  (body)        => post("/admin/movies", body),
  updateMovie:  (id, body)    => patch(`/admin/movies/${id}`, body),
  deleteMovie:  (id, body)    => del(`/admin/movies/${id}`, body),
  getAdminTheaters: (adminUserId) => get(`/admin/theaters?admin_user_id=${adminUserId}`),
  getAdminMovieScreenings: (id, adminUserId) => get(`/admin/movies/${id}/screenings?admin_user_id=${adminUserId}`),
  createMovieScreening: (id, body) => post(`/admin/movies/${id}/screenings`, body),
  updateMovieScreening: (id, body) => patch(`/admin/screenings/${id}`, body),
  deleteMovieScreening: (id, body) => del(`/admin/screenings/${id}`, body),
  getMovie:     (id)          => get(`/movies/${id}`),
  getGenres:    ()            => get("/genres"),
  createReview: (id, body)    => post(`/movies/${id}/reviews`, body),
  toggleWishlist: (body)      => post("/wishlist", body),
  getWishlist:  (userId)      => get(`/wishlist/${userId}`),

  // screenings
  getScreenings: (movieId, date) => get(`/movies/${movieId}/screenings` + (date ? `?date=${date}` : "")),
  getSeats:      (screeningId)   => get(`/screenings/${screeningId}/seats`),

  // reservations
  createReservation:  (body)   => post("/reservations", body),
  getUserReservations:(userId) => get(`/users/${userId}/reservations`),
  cancelReservation:  (id, body) => patch(`/reservations/${id}/cancel`, body),

  // activities
  getActivities:    ()               => get("/activities"),
  getAdminActivities: (adminUserId)  => get(`/admin/activities?admin_user_id=${adminUserId}`),
  createActivity:    (body)          => post("/admin/activities", body),
  updateActivity:    (id, body)      => patch(`/admin/activities/${id}`, body),
  deleteActivity:    (id, body)      => del(`/admin/activities/${id}`, body),
  getAdminActivitySlots: (id, adminUserId) => get(`/admin/activities/${id}/slots?admin_user_id=${adminUserId}`),
  createActivitySlot: (id, body)     => post(`/admin/activities/${id}/slots`, body),
  updateActivitySlot: (id, body)     => patch(`/admin/activity-slots/${id}`, body),
  deleteActivitySlot: (id, body)     => del(`/admin/activity-slots/${id}`, body),
  getActivitySlots: (id, date)       => get(`/activities/${id}/slots` + (date ? `?date=${date}` : "")),
  createActivityReservation: (body)  => post("/activity-reservations", body),
  getUserActivityReservations: (uid) => get(`/users/${uid}/activity-reservations`),
  cancelActivityReservation: (id, body) => patch(`/activity-reservations/${id}/cancel`, body),

  // concessions
  getProducts:          (category) => get("/products" + (category ? `?category=${category}` : "")),
  getAdminProducts:     (adminUserId) => get(`/admin/products?admin_user_id=${adminUserId}`),
  createProduct:        (body)     => post("/admin/products", body),
  updateProduct:        (id, body) => patch(`/admin/products/${id}`, body),
  deleteProduct:        (id, body) => del(`/admin/products/${id}`, body),
  createConcessionOrder:(body)     => post("/concession-orders", body),
  getUserConcessionOrders:(uid)    => get(`/users/${uid}/concession-orders`),
  cancelConcessionOrder: (id, body) => patch(`/concession-orders/${id}/cancel`, body),

  // payment
  createPayment: (body) => post("/payments", body),
  getPendingOrders: ({ userId, guestId }) => get("/pending-orders?" + new URLSearchParams(userId ? { user_id: userId } : { guest_id: guestId })),
  checkout: (body) => post("/payments/checkout", body),

  // users
  getUser:        (id) => get(`/users/${id}`),
  getUserPoints:  (id) => get(`/users/${id}/points`),
  getUserCoupons: (id) => get(`/users/${id}/coupons`),
};
