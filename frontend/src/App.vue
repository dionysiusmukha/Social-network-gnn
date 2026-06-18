<template>
  <div class="app-shell">
    <header class="topbar">
      <RouterLink to="/feed" class="brand" aria-label="FollowMe">
        <span class="brand-mark">F</span>
        <span class="brand-copy">
          <strong>FollowMe</strong>
          <small>social network</small>
        </span>
      </RouterLink>

      <nav class="nav" aria-label="Основная навигация">
        <RouterLink to="/feed">Лента</RouterLink>
        <RouterLink to="/recommendations">Рекомендации</RouterLink>
        <RouterLink to="/users">Люди</RouterLink>
      </nav>

      <div class="account">
        <template v-if="!currentUser">
          <RouterLink to="/login" class="text-action">
            Вход
          </RouterLink>

          <RouterLink to="/register" class="primary-action">
            Создать профиль
          </RouterLink>
        </template>

        <template v-else>
          <RouterLink
            :to="`/users/${currentUser.id}`"
            class="profile-pill"
          >
            <span
              class="profile-avatar"
              :style="avatarStyle(`${currentUser.username}-${currentUser.id}`)"
            >
              {{ currentUser.username[0].toUpperCase() }}
            </span>
            <span>{{ currentUser.username }}</span>
          </RouterLink>

          <button
            type="button"
            @click="logout"
            class="icon-action"
            aria-label="Выйти"
            title="Выйти"
          >
            <span aria-hidden="true">↗</span>
          </button>
        </template>
      </div>
    </header>

    <main class="main">
      <RouterView @auth-changed="loadCurrentUser" />
    </main>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { useRouter } from "vue-router";
import api from "./api/axios";
import { avatarStyle } from "./utils/avatarColor";

const router = useRouter();

const currentUser = ref(null);

async function loadCurrentUser() {
  const token = localStorage.getItem("access_token");

  if (!token) {
    currentUser.value = null;
    return;
  }

  try {
    const response = await api.get("/auth/me");

    currentUser.value = response.data;

    localStorage.setItem(
      "user",
      JSON.stringify(response.data)
    );
  } catch {
    currentUser.value = null;
  }
}

function logout() {
  localStorage.removeItem("access_token");
  localStorage.removeItem("user");

  currentUser.value = null;

  router.push("/login");
}

onMounted(() => {
  loadCurrentUser();
});
</script>

<style scoped>
.app-shell {
  min-height: 100vh;
}

.topbar {
  position: sticky;
  top: 0;
  z-index: 100;

  min-height: 74px;
  padding: 14px clamp(18px, 5vw, 56px);

  display: grid;
  grid-template-columns: minmax(170px, 1fr) auto minmax(170px, 1fr);
  align-items: center;
  gap: 20px;

  background: rgba(250, 252, 255, 0.9);
  border-bottom: 1px solid rgba(15, 23, 42, 0.08);
  backdrop-filter: blur(18px);
}

.brand {
  width: fit-content;
  display: inline-flex;
  align-items: center;
  gap: 11px;
}

.brand-mark {
  width: 42px;
  height: 42px;
  border-radius: 12px;

  display: inline-flex;
  align-items: center;
  justify-content: center;

  background: #101828;
  color: #ffffff;
  font-size: 20px;
  font-weight: 900;
  box-shadow: 0 10px 24px rgba(16, 24, 40, 0.18);
}

.brand-copy {
  display: flex;
  flex-direction: column;
  line-height: 1.05;
}

.brand-copy strong {
  color: #101828;
  font-size: 18px;
  font-weight: 900;
}

.brand-copy small {
  color: #667085;
  font-size: 11px;
  font-weight: 800;
  text-transform: uppercase;
}

.nav {
  padding: 6px;
  border: 1px solid rgba(15, 23, 42, 0.08);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.82);

  display: inline-flex;
  align-items: center;
  gap: 4px;
  box-shadow: 0 12px 34px rgba(15, 23, 42, 0.06);
}

.nav a {
  min-height: 36px;
  padding: 9px 14px;
  border-radius: 999px;

  display: inline-flex;
  align-items: center;

  color: #475467;
  font-size: 14px;
  font-weight: 800;
  white-space: nowrap;
}

.nav a:hover,
.nav a.router-link-active {
  background: #101828;
  color: #ffffff;
}

.account {
  justify-self: end;
  display: inline-flex;
  align-items: center;
  gap: 10px;
}

.text-action,
.primary-action,
.profile-pill,
.icon-action {
  min-height: 40px;
  border-radius: 999px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  font-weight: 850;
}

.text-action {
  padding: 0 12px;
  color: #475467;
}

.primary-action {
  padding: 0 16px;
  background: #101828;
  color: #ffffff;
  box-shadow: 0 12px 24px rgba(16, 24, 40, 0.16);
}

.profile-pill {
  gap: 9px;
  padding: 4px 12px 4px 5px;
  background: #ffffff;
  border: 1px solid rgba(15, 23, 42, 0.08);
  color: #101828;
}

.profile-avatar {
  width: 31px;
  height: 31px;
  border-radius: 50%;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: #ffffff;
  font-size: 13px;
  font-weight: 900;
}

.icon-action {
  width: 40px;
  border: 1px solid rgba(15, 23, 42, 0.08);
  background: #ffffff;
  color: #475467;
  box-shadow: none;
}

.main {
  width: min(1180px, calc(100% - 32px));
  margin: 0 auto;
  padding: 34px 0 56px;
}

@media (max-width: 860px) {
  .topbar {
    grid-template-columns: 1fr;
    gap: 12px;
  }

  .brand,
  .account {
    justify-self: center;
  }

  .nav {
    justify-self: center;
    max-width: 100%;
    overflow-x: auto;
  }
}

@media (max-width: 520px) {
  .brand-copy small {
    display: none;
  }

  .account {
    width: 100%;
    justify-content: center;
    flex-wrap: wrap;
  }

  .profile-pill span:last-child {
    max-width: 150px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .main {
    width: min(100% - 22px, 1180px);
    padding-top: 22px;
  }
}
</style>
