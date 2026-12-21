import axios from "axios";

const http = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "",
  timeout: 15000,
});

// Actions only. Live data is read from Supabase (or polled in offline mode).
export const api = {
  health: () => http.get("/api/health"),
  demo: (city) => http.get("/api/demo", { params: city ? { city } : undefined }),
  roadRoute: (waypoints) => http.post("/api/routes/road", { waypoints }),
};
