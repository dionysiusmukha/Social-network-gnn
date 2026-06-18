<template>
  <div class="profile">
    <section v-if="user" class="profile-card">
      <div class="profile-top">
        <div
          class="avatar"
          :style="avatarStyle(`${user.username}-${user.id}`)"
        >
          {{ user.username[0].toUpperCase() }}
        </div>

        <div class="profile-info">
          <h1>{{ user.username }}</h1>

          <p class="email">
            {{ user.email }}
          </p>

          <p v-if="user.bio" class="bio">
            {{ user.bio }}
          </p>

          <div v-if="user.interests" class="interests">
            <span
              v-for="interest in parsedInterests"
              :key="interest"
              class="tag"
            >
              {{ interest }}
            </span>
          </div>
        </div>
      </div>

      <div class="stats">
        <div>
          <strong>{{ user.stats.posts_count }}</strong>
          <span>Посты</span>
        </div>

        <button
          type="button"
          class="stat-button"
          @click="openConnections('following')"
        >
          <strong>{{ user.stats.following_count }}</strong>
          <span>Подписки</span>
        </button>

        <button
          type="button"
          class="stat-button"
          @click="openConnections('followers')"
        >
          <strong>{{ user.stats.followers_count }}</strong>
          <span>Подписчики</span>
        </button>

        <div>
          <strong>{{ user.stats.likes_received_count }}</strong>
          <span>Лайки</span>
        </div>
      </div>

      <div class="profile-actions">
        <button
          v-if="currentUser && user && currentUser.id === user.id && !isEditingProfile"
          @click="startEditProfile"
          class="secondary-button"
        >
          Редактировать профиль
        </button>

        <button
          v-if="currentUser && currentUser.id !== user.id"
          @click="toggleFollow"
          class="primary-button"
        >
          {{ isFollowing ? "Отписаться" : "Подписаться" }}
        </button>
      </div>

      <div
        v-if="isEditingProfile"
        class="edit-profile"
      >
        <textarea
          v-model="profileForm.bio"
          placeholder="О себе"
        ></textarea>

        <input
          v-model="profileForm.interests"
          type="text"
          placeholder="Интересы через запятую"
        />

        <div class="edit-actions">
          <button @click="saveProfile" class="primary-button">
            Сохранить
          </button>

          <button @click="cancelEditProfile" class="secondary-button">
            Отмена
          </button>
        </div>
      </div>
    </section>

    <section
      v-if="connectionsMode"
      class="connections-card"
    >
      <div class="connections-header">
        <div>
          <h2>{{ connectionsTitle }}</h2>
          <p>{{ connections.length }} пользователей</p>
        </div>

        <button
          type="button"
          class="secondary-button"
          @click="closeConnections"
        >
          Закрыть
        </button>
      </div>

      <div
        v-if="connections.length > 0"
        class="connections-list"
      >
        <RouterLink
          v-for="connection in connections"
          :key="connection.id"
          :to="`/users/${connection.id}`"
          class="connection-item"
          @click="closeConnections"
        >
          <span
            class="connection-avatar"
            :style="avatarStyle(`${connection.username}-${connection.id}`)"
          >
            {{ connection.username[0].toUpperCase() }}
          </span>

          <span class="connection-info">
            <strong>{{ connection.username }}</strong>
            <small>{{ connection.email }}</small>
          </span>
        </RouterLink>
      </div>

      <p v-else class="empty">
        {{ connectionsEmptyText }}
      </p>
    </section>

    <p v-if="error" class="error">
      {{ error }}
    </p>

    <section class="posts-card">
      <div class="section-title">
        <h2>Посты пользователя</h2>
        <p>Публикации, созданные этим пользователем</p>
      </div>

      <article
        v-for="post in posts"
        :key="post.id"
        class="post"
      >
        <div v-if="editingPostId === post.id" class="edit-box">
          <textarea
            v-model="editingText"
            class="edit-textarea"
          ></textarea>

          <div class="edit-actions">
            <button @click="saveEdit(post.id)" class="primary-button">
              Сохранить
            </button>

            <button @click="cancelEdit" class="secondary-button">
              Отмена
            </button>
          </div>
        </div>

        <p v-else class="post-text">
          {{ post.text }}
        </p>

        <div class="post-footer">
          <div class="post-meta">
            <LikeButton
              v-if="currentUser"
              :liked="post.is_liked"
              :count="post.likes_count"
              @toggle="toggleLike(post)"
            />
          </div>

          <div
            v-if="currentUser && user && currentUser.id === user.id"
            class="post-actions"
          >
            <button
              @click="startEdit(post)"
              class="icon-button edit"
            >
              Редактировать
            </button>

            <button
              @click="deletePost(post.id)"
              class="icon-button delete"
            >
              Удалить
            </button>
          </div>
        </div>
      </article>

      <p v-if="posts.length === 0" class="empty">
        У пользователя пока нет постов.
      </p>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from "vue";
import { useRoute } from "vue-router";
import api from "../api/axios";
import LikeButton from "../components/LikeButton.vue";
import { avatarStyle } from "../utils/avatarColor";

const route = useRoute();

const user = ref(null);
const posts = ref([]);
const error = ref("");
const isFollowing = ref(false);
const connectionsMode = ref(null);
const connections = ref([]);

const editingPostId = ref(null);
const editingText = ref("");

const isEditingProfile = ref(false);

const profileForm = ref({
  bio: "",
  interests: "",
});

const currentUser = JSON.parse(
  localStorage.getItem("user")
);

const parsedInterests = computed(() => {
  if (!user.value?.interests) {
    return [];
  }

  return user.value.interests
    .split(",")
    .map(item => item.trim())
    .filter(Boolean);
});

const connectionsTitle = computed(() => {
  return connectionsMode.value === "followers"
    ? "Подписчики"
    : "Подписки";
});

const connectionsEmptyText = computed(() => {
  return connectionsMode.value === "followers"
    ? "У пользователя пока нет подписчиков."
    : "Пользователь пока ни на кого не подписан.";
});

async function loadProfile() {
  error.value = "";

  const userId = route.params.id;

  try {
    const userResponse = await api.get(`/users/${userId}`);
    user.value = userResponse.data;

    const postsResponse = await api.get(`/users/${userId}/posts`);
    posts.value = postsResponse.data;

    await checkFollowing();
  } catch (err) {
    error.value =
      err.response?.data?.detail || "Ошибка загрузки профиля";
  }
}

async function checkFollowing() {
  if (!currentUser || !user.value) {
    return;
  }

  const response = await api.get(`/following/${currentUser.id}`);

  isFollowing.value = response.data.some(
    item => item.id === user.value.id
  );
}

async function toggleFollow() {
  if (!user.value) {
    return;
  }

  try {
    if (isFollowing.value) {
      await api.delete(`/follow/${user.value.id}`);
      isFollowing.value = false;
      user.value.stats.followers_count -= 1;
    } else {
      await api.post(`/follow/${user.value.id}`);
      isFollowing.value = true;
      user.value.stats.followers_count += 1;
    }
  } catch (err) {
    error.value =
      err.response?.data?.detail || "Ошибка подписки";
  }
}

async function openConnections(mode) {
  if (!user.value) {
    return;
  }

  error.value = "";
  connectionsMode.value = mode;

  try {
    const endpoint = mode === "followers"
      ? `/followers/${user.value.id}`
      : `/following/${user.value.id}`;

    const response = await api.get(endpoint);
    connections.value = response.data;
  } catch (err) {
    connections.value = [];
    error.value =
      err.response?.data?.detail || "Ошибка загрузки списка";
  }
}

function closeConnections() {
  connectionsMode.value = null;
  connections.value = [];
}

function startEditProfile() {
  if (!user.value) {
    return;
  }

  profileForm.value = {
    bio: user.value.bio || "",
    interests: user.value.interests || "",
  };

  isEditingProfile.value = true;
}

function cancelEditProfile() {
  isEditingProfile.value = false;
}

async function saveProfile() {
  error.value = "";

  try {
    const response = await api.put("/users/me", profileForm.value);

    user.value = {
      ...user.value,
      bio: response.data.bio,
      interests: response.data.interests,
    };

    const savedUser = JSON.parse(
      localStorage.getItem("user")
    );

    if (savedUser && savedUser.id === user.value.id) {
      localStorage.setItem(
        "user",
        JSON.stringify({
          ...savedUser,
          bio: response.data.bio,
          interests: response.data.interests,
        })
      );
    }

    isEditingProfile.value = false;
  } catch (err) {
    error.value =
      err.response?.data?.detail || "Ошибка обновления профиля";
  }
}

async function deletePost(postId) {
  error.value = "";

  try {
    await api.delete(`/posts/${postId}`);

    posts.value = posts.value.filter(
      post => post.id !== postId
    );

    if (user.value?.stats?.posts_count > 0) {
      user.value.stats.posts_count -= 1;
    }
  } catch (err) {
    error.value =
      err.response?.data?.detail || "Ошибка удаления поста";
  }
}

function startEdit(post) {
  editingPostId.value = post.id;
  editingText.value = post.text;
}

function cancelEdit() {
  editingPostId.value = null;
  editingText.value = "";
}

async function saveEdit(postId) {
  error.value = "";

  try {
    const response = await api.put(`/posts/${postId}`, {
      text: editingText.value,
    });

    posts.value = posts.value.map(post =>
      post.id === postId ? response.data : post
    );

    cancelEdit();
  } catch (err) {
    error.value =
      err.response?.data?.detail || "Ошибка редактирования поста";
  }
}

async function toggleLike(post) {
  error.value = "";

  try {
    const response = post.is_liked
      ? await api.delete(`/posts/${post.id}/like`)
      : await api.post(`/posts/${post.id}/like`);

    const previousLikesCount = post.likes_count;

    posts.value = posts.value.map(item =>
      item.id === post.id ? response.data : item
    );

    if (user.value?.stats && post.user_id === user.value.id) {
      user.value.stats.likes_received_count +=
        response.data.likes_count - previousLikesCount;
    }
  } catch (err) {
    error.value =
      err.response?.data?.detail || "Ошибка обновления лайка";
  }
}

onMounted(() => {
  loadProfile();
});

watch(
  () => route.params.id,
  () => {
    closeConnections();
    loadProfile();
  }
);
</script>

<style scoped>
.profile {
  max-width: 980px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.profile-card,
.posts-card,
.connections-card {
  padding: 28px;
  border-radius: 24px;
  background: rgba(15, 23, 42, 0.72);
  border: 1px solid rgba(255, 255, 255, 0.1);
  box-shadow: 0 18px 50px rgba(0, 0, 0, 0.28);
  backdrop-filter: blur(18px);
}

.profile-top {
  display: flex;
  align-items: flex-start;
  gap: 20px;
}

.avatar {
  width: 82px;
  height: 82px;
  border-radius: 24px;
  flex-shrink: 0;

  display: flex;
  align-items: center;
  justify-content: center;

  background: linear-gradient(135deg, #7c3aed, #06b6d4);
  color: white;
  font-size: 34px;
  font-weight: 900;

  box-shadow: 0 18px 45px rgba(124, 58, 237, 0.35);
}

.profile-info {
  min-width: 0;
}

h1 {
  margin: 0;
  font-size: 34px;
  letter-spacing: -0.04em;
}

.email {
  margin: 8px 0 0;
  color: #94a3b8;
}

.bio {
  margin: 16px 0 0;
  max-width: 720px;
  color: #cbd5e1;
  line-height: 1.6;
}

.interests {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 16px;
}

.tag {
  padding: 7px 11px;
  border-radius: 999px;
  background: rgba(124, 58, 237, 0.16);
  color: #c4b5fd;
  border: 1px solid rgba(124, 58, 237, 0.25);
  font-size: 13px;
  font-weight: 700;
}

.stats {
  display: flex;
  gap: 14px;
  margin-top: 24px;
}

.stats div,
.stat-button {
  min-width: 120px;
  padding: 14px;
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.06);
  text-align: left;
}

.stat-button {
  border: none;
  cursor: pointer;
}

.stats strong {
  display: block;
  font-size: 22px;
  color: #f8fafc;
}

.stats span {
  color: #94a3b8;
  font-size: 13px;
}

.profile-actions {
  display: flex;
  gap: 12px;
  margin-top: 22px;
}

.connections-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 16px;
}

.connections-header h2 {
  margin: 0;
  color: #f8fafc;
}

.connections-header p {
  margin: 6px 0 0;
  color: #94a3b8;
}

.connections-list {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 10px;
}

.connection-item {
  min-width: 0;
  padding: 12px;
  border-radius: 16px;
  display: flex;
  align-items: center;
  gap: 10px;
  background: rgba(255, 255, 255, 0.08);
}

.connection-avatar {
  width: 42px;
  height: 42px;
  border-radius: 14px;
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: #ffffff;
  font-weight: 950;
}

.connection-info {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.connection-info strong {
  overflow: hidden;
  color: #f8fafc;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.connection-info small {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

button {
  border: none;
  cursor: pointer;
  font-weight: 800;
}

.primary-button {
  padding: 12px 16px;
  border-radius: 14px;
  color: white;
  background: linear-gradient(135deg, #7c3aed, #06b6d4);
}

.secondary-button {
  padding: 12px 16px;
  border-radius: 14px;
  color: #e2e8f0;
  background: rgba(255, 255, 255, 0.09);
}

.edit-profile {
  margin-top: 20px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.edit-profile textarea,
.edit-profile input,
.edit-textarea {
  width: 100%;
  padding: 14px 16px;
  border-radius: 16px;
  border: 1px solid rgba(255, 255, 255, 0.12);
  background: rgba(255, 255, 255, 0.08);
  color: #f8fafc;
  font-family: inherit;
  font-size: 15px;
}

.edit-box {
  padding: 16px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 18px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  background: rgba(255, 255, 255, 0.06);
}

.edit-profile textarea,
.edit-textarea {
  min-height: 140px;
  resize: vertical;
}

.edit-actions {
  display: flex;
  justify-content: flex-end;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 0;
}

.section-title h2 {
  margin: 0;
  font-size: 24px;
}

.section-title p {
  margin: 6px 0 24px;
  color: #94a3b8;
}

.post {
  padding: 22px;
  border-radius: 20px;
  margin-top: 14px;
  background: rgba(15, 23, 42, 0.68);
  border: 1px solid rgba(255, 255, 255, 0.1);
}

.post-text {
  margin: 0 0 18px;
  color: #e2e8f0;
  line-height: 1.6;
}

.post-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.post-meta {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}

small {
  color: #94a3b8;
}

.post-actions {
  display: flex;
  gap: 8px;
}

.icon-button {
  padding: 9px 12px;
  border-radius: 12px;
  font-size: 13px;
}

.icon-button.edit {
  color: #e2e8f0;
  background: rgba(255, 255, 255, 0.09);
}

.icon-button.delete {
  color: white;
  background: linear-gradient(135deg, #ef4444, #dc2626);
}

.error {
  color: #f87171;
}

.empty {
  color: #94a3b8;
}

@media (max-width: 700px) {
  .profile-top,
  .post-footer,
  .profile-actions,
  .connections-header {
    flex-direction: column;
    align-items: flex-start;
  }

  .stats {
    flex-direction: column;
  }

  .stats div,
  .stat-button {
    width: 100%;
  }
}
</style>

<style scoped>
.profile {
  max-width: 1040px;
}

.profile-card,
.posts-card,
.connections-card {
  border: 1px solid rgba(15, 23, 42, 0.08);
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.92);
  color: #101828;
  box-shadow: 0 20px 52px rgba(16, 24, 40, 0.1);
  backdrop-filter: none;
}

.avatar {
  border-radius: 18px;
  box-shadow: 0 16px 32px rgba(14, 165, 164, 0.22);
}

h1,
.section-title h2 {
  color: #101828 !important;
  letter-spacing: 0;
}

.email,
.bio,
.section-title p,
small,
.empty {
  color: #667085 !important;
}

.tag {
  border-color: rgba(14, 165, 164, 0.22);
  background: rgba(14, 165, 164, 0.1);
  color: #0f766e;
}

.stats div,
.stat-button {
  border: 1px solid rgba(15, 23, 42, 0.08);
  border-radius: 8px;
  background: #f8fafc;
}

.stats strong {
  color: #101828;
}

.stats span {
  color: #667085;
}

.stat-button:hover {
  border-color: rgba(14, 165, 164, 0.28);
  background: #ffffff;
}

.connections-header h2 {
  color: #101828;
}

.connections-header p {
  color: #667085;
}

.connection-item {
  border: 1px solid rgba(15, 23, 42, 0.08);
  border-radius: 8px;
  background: #ffffff;
}

.connection-info strong {
  color: #101828;
}

.primary-button {
  border-radius: 999px;
  background: #101828;
  box-shadow: 0 12px 24px rgba(16, 24, 40, 0.16);
}

.secondary-button,
.icon-button.edit {
  border: 1px solid rgba(15, 23, 42, 0.08);
  border-radius: 999px;
  background: #ffffff;
  color: #344054;
}

.edit-profile textarea,
.edit-profile input,
.edit-textarea {
  border: 1px solid rgba(15, 23, 42, 0.1);
  border-radius: 8px;
  background: #ffffff;
  color: #101828;
}

.edit-box {
  border: 1px solid rgba(15, 23, 42, 0.08);
  border-radius: 8px;
  background: #f8fafc;
}

.post {
  border: 1px solid rgba(15, 23, 42, 0.08);
  border-radius: 8px;
  background: #ffffff;
}

.post-text {
  color: #344054;
}

.icon-button.delete {
  border-radius: 999px;
  background: #fff1f3;
  color: #be123c;
}

</style>
