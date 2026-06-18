<template>
  <div class="feed-page">
    <section class="composer-panel">
      <div class="composer-copy">
        <p class="eyebrow">Live feed</p>
        <h1>Лента</h1>
        <p>Публикуйте короткие обновления и быстро реагируйте на посты.</p>
      </div>

      <form class="composer" @submit.prevent="createPost">
        <textarea
          v-model="newPostText"
          placeholder="Что нового?"
          required
        ></textarea>

        <button type="submit" class="publish-button">
          Опубликовать
        </button>
      </form>

      <p v-if="error" class="error">
        {{ error }}
      </p>
    </section>

    <div class="content-grid">
      <section class="posts-column" aria-label="Посты">
        <article
          v-for="post in posts"
          :key="post.id"
          class="post-card"
        >
          <div class="post-header">
            <RouterLink
              :to="`/users/${post.user_id}`"
              class="author-avatar"
              :aria-label="`Открыть профиль ${post.username}`"
              :style="avatarStyle(`${post.username}-${post.user_id}`)"
            >
              {{ post.username[0].toUpperCase() }}
            </RouterLink>

            <div>
              <RouterLink
                :to="`/users/${post.user_id}`"
                class="author"
              >
                {{ post.username }}
              </RouterLink>
            </div>
          </div>

          <div v-if="editingPostId === post.id" class="edit-box">
            <textarea
              v-model="editingText"
              class="edit-textarea"
            ></textarea>

            <div class="edit-actions">
              <button type="button" @click="saveEdit(post.id)">
                Сохранить
              </button>

              <button type="button" class="ghost-button" @click="cancelEdit">
                Отмена
              </button>
            </div>
          </div>

          <p v-else class="post-text">
            {{ post.text }}
          </p>

          <div class="post-footer">
            <LikeButton
              :liked="post.is_liked"
              :count="post.likes_count"
              @toggle="toggleLike(post)"
            />

            <div
              v-if="currentUser && currentUser.id === post.user_id"
              class="post-actions"
            >
              <button
                type="button"
                @click="startEdit(post)"
                class="icon-button edit-button"
              >
                ✎
                <span>Редактировать</span>
              </button>

              <button
                type="button"
                @click="deletePost(post.id)"
                class="icon-button delete-button"
              >
                ×
                <span>Удалить</span>
              </button>
            </div>
          </div>
        </article>

        <section v-if="posts.length === 0" class="empty-state">
          <h2>Пока нет постов</h2>
          <p>Создайте первый пост, чтобы оживить ленту.</p>
        </section>
      </section>

      <aside class="recommendations-panel" aria-label="Возможные подписки">
        <div class="section-title">
          <div>
            <p class="eyebrow">Suggestions</p>
            <h2>Возможные подписки</h2>
          </div>

          <button
            type="button"
            class="refresh-button"
            @click="recalculateRecommendations"
            aria-label="Обновить рекомендации"
            title="Обновить рекомендации"
          >
            ↻
          </button>
        </div>

        <div class="recommendations-list">
          <article
            v-for="rec in recommendations"
            :key="rec.recommended_user_id"
            class="recommendation"
          >
            <div class="rec-main">
              <RouterLink
                :to="`/users/${rec.recommended_user_id}`"
                class="rec-avatar"
                :aria-label="`Открыть профиль ${rec.username}`"
                :style="avatarStyle(`${rec.username}-${rec.recommended_user_id}`)"
              >
                {{ rec.username[0].toUpperCase() }}
              </RouterLink>

              <div class="rec-info">
                <RouterLink
                  :to="`/users/${rec.recommended_user_id}`"
                  class="rec-name"
                >
                  {{ rec.username }}
                </RouterLink>

                <p v-if="rec.explanation" class="explanation">
                  {{ rec.explanation }}
                </p>

                <div class="rec-meta">
                  <span>{{ rec.common_connections_count || 0 }} связей</span>
                </div>
              </div>
            </div>

            <button
              type="button"
              class="follow-button"
              @click="followRecommended(rec.recommended_user_id)"
            >
              Подписаться
            </button>
          </article>
        </div>

        <p v-if="recommendations.length === 0" class="empty">
          Пока нет рекомендаций.
        </p>
      </aside>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from "vue";
import LikeButton from "../components/LikeButton.vue";
import api from "../api/axios";
import { avatarStyle } from "../utils/avatarColor";

const recommendations = ref([]);
const posts = ref([]);
const newPostText = ref("");
const error = ref("");

const currentUser = JSON.parse(
  localStorage.getItem("user")
);

const editingPostId = ref(null);
const editingText = ref("");

async function loadRecommendations() {
  try {
    const response = await api.get("/recommendations", {
      params: {
        limit: 5,
      },
    });
    recommendations.value = response.data;
  } catch (err) {
    console.log("Ошибка загрузки рекомендаций", err);
  }
}

async function loadFeed() {
  error.value = "";

  try {
    const response = await api.get("/feed");
    posts.value = response.data;
  } catch (err) {
    error.value =
      err.response?.data?.detail || "Ошибка загрузки ленты";
  }
}

async function createPost() {
  error.value = "";

  try {
    const response = await api.post("/posts", {
      text: newPostText.value,
    });

    posts.value.unshift(response.data);
    newPostText.value = "";
  } catch (err) {
    error.value =
      err.response?.data?.detail || "Ошибка создания поста";
  }
}

async function followRecommended(userId) {
  try {
    await api.post(`/follow/${userId}`);

    recommendations.value = recommendations.value.filter(
      rec => rec.recommended_user_id !== userId
    );

    try {
      await prependUserPosts(userId);
    } catch (err) {
      await loadFeed();
    }
  } catch (err) {
    error.value =
      err.response?.data?.detail || "Ошибка подписки";
  }
}

async function prependUserPosts(userId) {
  const response = await api.get(`/users/${userId}/posts`);
  const existingPostIds = new Set(
    posts.value.map(post => post.id)
  );
  const freshPosts = response.data.filter(
    post => !existingPostIds.has(post.id)
  );

  posts.value = [
    ...freshPosts,
    ...posts.value,
  ];
}

async function toggleLike(post) {
  error.value = "";

  try {
    const response = post.is_liked
      ? await api.delete(`/posts/${post.id}/like`)
      : await api.post(`/posts/${post.id}/like`);

    posts.value = posts.value.map(item =>
      item.id === post.id ? response.data : item
    );
  } catch (err) {
    error.value =
      err.response?.data?.detail || "Ошибка обновления лайка";
  }
}

async function recalculateRecommendations() {
  error.value = "";

  try {
    await api.post("/recommendations/recalculate");
    await loadRecommendations();
  } catch (err) {
    error.value =
      err.response?.data?.detail || "Ошибка обновления рекомендаций";
  }
}

async function deletePost(postId) {
  error.value = "";

  try {
    await api.delete(`/posts/${postId}`);

    posts.value = posts.value.filter(
      post => post.id !== postId
    );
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

onMounted(() => {
  loadFeed();
  loadRecommendations();
});
</script>

<style scoped>
.feed-page {
  display: flex;
  flex-direction: column;
  gap: 22px;
}

.composer-panel {
  padding: clamp(22px, 4vw, 34px);
  border: 1px solid rgba(15, 23, 42, 0.08);
  border-radius: 8px;

  display: flex;
  flex-direction: column;
  gap: 18px;

  background: rgba(255, 255, 255, 0.9);
  box-shadow: 0 18px 48px rgba(16, 24, 40, 0.09);
}

.composer-copy {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-width: 720px;
}

.eyebrow {
  margin: 0;
  color: #0f766e;
  font-size: 12px;
  font-weight: 950;
  text-transform: uppercase;
}

h1,
h2 {
  margin: 0;
  color: #101828;
}

h1 {
  font-size: clamp(38px, 7vw, 64px);
  line-height: 0.95;
}

.composer-copy p:last-child {
  max-width: 620px;
  margin: 0;
  color: #667085;
  line-height: 1.55;
}

.composer {
  display: flex;
  flex-direction: column;
  gap: 14px;
  width: 100%;
}

textarea {
  width: 100%;
  min-height: 132px;
  padding: 16px 18px;
  resize: vertical;
  border: 1px solid rgba(15, 23, 42, 0.1);
  border-radius: 8px;
  background: #ffffff;
  color: #101828;
  font-size: 15px;
  line-height: 1.5;
  outline: none;
}

textarea:focus {
  border-color: rgba(14, 165, 164, 0.5);
  box-shadow: 0 0 0 4px rgba(14, 165, 164, 0.12);
}

.publish-button,
.follow-button,
.edit-actions button {
  min-height: 42px;
  padding: 0 16px;
  border: none;
  border-radius: 999px;
  background: #101828;
  color: #ffffff;
  font-weight: 900;
  box-shadow: 0 12px 24px rgba(16, 24, 40, 0.16);
}

.publish-button {
  align-self: flex-end;
}

.content-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 360px;
  align-items: start;
  gap: 22px;
}

.posts-column {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.post-card,
.recommendations-panel {
  border: 1px solid rgba(15, 23, 42, 0.08);
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.9);
  box-shadow: 0 18px 42px rgba(16, 24, 40, 0.08);
}

.post-card {
  padding: 22px;
  animation: fade-up 0.28s ease both;
}

.post-card:hover {
  border-color: rgba(14, 165, 164, 0.28);
}

.post-header {
  display: flex;
  align-items: center;
  gap: 12px;
}

.author-avatar,
.rec-avatar {
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: #0ea5a4;
  color: #ffffff;
  font-weight: 950;
}

.author-avatar {
  width: 46px;
  height: 46px;
  border-radius: 15px;
  font-size: 18px;
}

.author {
  display: block;
  color: #101828;
  font-size: 16px;
  font-weight: 950;
}

.post-text {
  margin: 18px 0 20px;
  color: #344054;
  font-size: 16px;
  line-height: 1.68;
  white-space: pre-wrap;
}

.post-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
}

.post-actions,
.edit-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}

.icon-button {
  min-height: 38px;
  padding: 0 12px;
  border: 1px solid rgba(15, 23, 42, 0.08);
  border-radius: 999px;
  display: inline-flex;
  align-items: center;
  gap: 7px;
  background: #ffffff;
  color: #475467;
  font-size: 13px;
  font-weight: 850;
  box-shadow: none;
}

.delete-button {
  color: #be123c;
  border-color: rgba(190, 18, 60, 0.15);
  background: #fff1f3;
}

.edit-box {
  margin-top: 18px;
  padding: 16px;
  border: 1px solid rgba(15, 23, 42, 0.08);
  border-radius: 8px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  background: #f8fafc;
}

.edit-textarea {
  min-height: 142px;
}

.edit-actions {
  justify-content: flex-end;
  gap: 10px;
}

.ghost-button {
  background: #f2f4f7 !important;
  color: #344054 !important;
  box-shadow: none !important;
}

.recommendations-panel {
  position: sticky;
  top: 96px;
  max-height: calc(100vh - 112px);
  padding: 18px;
  overflow-y: auto;
  overscroll-behavior: contain;
}

.section-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
}

.section-title h2 {
  font-size: 21px;
}

.refresh-button {
  width: 40px;
  height: 40px;
  border: 1px solid rgba(15, 23, 42, 0.08);
  border-radius: 999px;
  background: #ffffff;
  color: #101828;
  font-size: 18px;
  font-weight: 950;
  box-shadow: none;
}

.recommendations-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.recommendation {
  padding: 14px;
  border: 1px solid rgba(15, 23, 42, 0.08);
  border-radius: 8px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  background: #ffffff;
}

.rec-main {
  display: flex;
  align-items: flex-start;
  gap: 11px;
  min-width: 0;
}

.rec-avatar {
  width: 38px;
  height: 38px;
  border-radius: 13px;
  font-size: 15px;
}

.rec-info {
  min-width: 0;
}

.rec-name {
  display: block;
  overflow: hidden;
  color: #101828;
  font-weight: 950;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.explanation {
  margin: 4px 0 0;
  color: #667085;
  font-size: 13px;
  line-height: 1.45;
}

.rec-meta {
  margin-top: 8px;
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.rec-meta span {
  min-height: 28px;
  padding: 6px 9px;
  border-radius: 999px;
  display: inline-flex;
  align-items: center;
  background: #f2f4f7;
  color: #475467;
  font-size: 12px;
  font-weight: 850;
}

.follow-button {
  min-height: 38px;
  align-self: stretch;
  justify-content: center;
  background: #0ea5a4;
  box-shadow: 0 12px 24px rgba(14, 165, 164, 0.16);
}

.empty-state {
  min-height: 220px;
  padding: 28px;
  border: 1px dashed rgba(15, 23, 42, 0.18);
  border-radius: 8px;
  display: grid;
  place-items: center;
  gap: 6px;
  background: rgba(255, 255, 255, 0.72);
  text-align: center;
}

.empty-state h2 {
  margin: 0;
}

.empty-state p,
.empty {
  margin: 0;
  color: #667085;
}

@keyframes fade-up {
  from {
    opacity: 0;
    transform: translateY(8px);
  }

  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@media (max-width: 980px) {
  .content-grid {
    grid-template-columns: 1fr;
  }

  .recommendations-panel {
    position: static;
  }
}

@media (max-width: 620px) {
  .post-footer {
    align-items: flex-start;
    flex-direction: column;
  }

  .post-actions {
    width: 100%;
  }

  .icon-button {
    flex: 1;
  }
}
</style>
