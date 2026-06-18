import { createRouter, createWebHistory } from "vue-router";

import LoginView from "../views/LoginView.vue";
import RegisterView from "../views/RegisterView.vue";
import FeedView from "../views/FeedView.vue";
import ProfileView from "../views/ProfileView.vue";
import UsersView from "../views/UsersView.vue";
import RecommendationsView from "../views/RecommendationsView.vue";

const routes = [
  {
    path: "/",
    redirect: "/feed",
  },
  {
    path: "/login",
    component: LoginView,
  },
  {
    path: "/register",
    component: RegisterView,
  },
  {
    path: "/feed",
    component: FeedView,
    meta: { requiresAuth: true },
  },
  {
    path: "/users",
    component: UsersView,
    meta: { requiresAuth: true },
  },
  {
    path: "/users/:id",
    component: ProfileView,
    meta: { requiresAuth: true },
  },
  {
    path: "/recommendations",
    component: RecommendationsView,
    meta: { requiresAuth: true },
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

router.beforeEach((to) => {
  const token = localStorage.getItem("access_token");

  if (to.meta.requiresAuth && !token) {
    return "/login";
  }

  if ((to.path === "/login" || to.path === "/register") && token) {
    return "/feed";
  }
});

export default router;