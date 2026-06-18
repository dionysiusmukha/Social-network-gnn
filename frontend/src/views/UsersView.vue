<template>
  <div class="users">
    <h1>Пользователи</h1>
    <input
      v-model="search"
      type="text"
      placeholder="Поиск по username"
      class="search"
    />

    <p v-if="error" class="error">
      {{ error }}
    </p>

    <section class="list">
      <article
        v-for="user in users"
        :key="user.id"
        class="card"
      >
        <div class="user-card-top">
          <RouterLink
            :to="`/users/${user.id}`"
            class="user-avatar"
            :aria-label="`Открыть профиль ${user.username}`"
            :style="avatarStyle(`${user.username}-${user.id}`)"
          >
            {{ user.username[0].toUpperCase() }}
          </RouterLink>

          <RouterLink
            :to="`/users/${user.id}`"
            class="username"
          >
            {{ user.username }}
          </RouterLink>
        </div>

        <p>{{ user.email }}</p>

        <small>
          ID: {{ user.id }}
        </small>
      </article>
    </section>
  </div>
</template>

<script setup>
import { onMounted, ref, watch } from "vue";
import api from "../api/axios";
import { avatarStyle } from "../utils/avatarColor";


const users = ref([]);
const error = ref("");
const search = ref("");

async function loadUsers() {
  error.value = "";

  try {
    const response = await api.get("/users", {
      params: {
        search: search.value || undefined,
      },
    });

    users.value = response.data;
  } catch (err) {
    error.value =
      err.response?.data?.detail || "Ошибка загрузки пользователей";
  }
}

watch(search, () => {
  loadUsers();
});

onMounted(() => {
  loadUsers();
});
</script>

<style scoped>
.users {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

h1 {
  margin-top: 0;
}

.list {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 16px;
}

.card {
  padding: 20px;
  background: white;
  border: 1px solid #e5e7eb;
  border-radius: 16px;
}

.username {
  font-weight: 700;
  font-size: 18px;
}

.card p {
  color: #6b7280;
}

small {
  color: #9ca3af;
}

.error {
  color: #dc2626;
}

.search {
  max-width: 360px;
  padding: 12px 14px;
  border: 1px solid #d1d5db;
  border-radius: 10px;
  font-size: 15px;
}
</style>

<style scoped>
.users {
  gap: 22px;
}

h1 {
  margin: 0;
  color: #101828 !important;
  font-size: clamp(34px, 6vw, 56px);
  line-height: 0.95;
}

.search {
  width: min(100%, 420px);
  max-width: none;
  padding: 14px 16px;
  border: 1px solid rgba(15, 23, 42, 0.1) !important;
  border-radius: 8px;
  background: #ffffff !important;
  color: #101828 !important;
  box-shadow: 0 12px 28px rgba(16, 24, 40, 0.07);
}

.search:focus {
  outline: none;
  border-color: rgba(14, 165, 164, 0.5) !important;
  box-shadow: 0 0 0 4px rgba(14, 165, 164, 0.12);
}

.list {
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 18px;
}

.card {
  padding: 22px;
  border: 1px solid rgba(15, 23, 42, 0.08) !important;
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.9) !important;
  color: #101828 !important;
  box-shadow: 0 18px 42px rgba(16, 24, 40, 0.08);
}

.user-card-top {
  display: flex;
  align-items: center;
  gap: 12px;
}

.user-avatar {
  width: 44px;
  height: 44px;
  border-radius: 15px;
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: #ffffff;
  font-size: 18px;
  font-weight: 950;
}

.username {
  color: #101828 !important;
  font-size: 19px;
  font-weight: 950;
}

.card p {
  color: #667085 !important;
}

small {
  min-height: 30px;
  padding: 6px 10px;
  border-radius: 999px;
  display: inline-flex;
  align-items: center;
  background: #f2f4f7;
  color: #475467 !important;
  font-size: 12px;
  font-weight: 850;
}
</style>
