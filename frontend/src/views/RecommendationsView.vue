<template>
  <div class="recommendations-page">
    <section class="page-hero">
      <div>
        <p class="eyebrow">Graph powered matching</p>
        <h1>Рекомендации</h1>
        <p class="lead">
          Люди, которых стоит увидеть первыми: похожие интересы и сигналы активности собраны в один список.
        </p>
      </div>

      <button
        type="button"
        class="refresh-button"
        :disabled="isRefreshing"
        @click="recalculateRecommendations"
      >
        <span aria-hidden="true">↻</span>
        {{ isRefreshing ? "Обновляем" : "Обновить" }}
      </button>
    </section>

    <p v-if="error" class="error">
      {{ error }}
    </p>

    <section v-if="recommendations.length > 0" class="recommendations-grid">
      <article
        v-for="rec in recommendations"
        :key="rec.recommended_user_id"
        class="recommendation-card"
        :class="{ celebrating: celebratingId === rec.recommended_user_id }"
      >
        <div class="card-top">
          <RouterLink
            :to="`/users/${rec.recommended_user_id}`"
            class="avatar"
            :aria-label="`Открыть профиль ${rec.username}`"
            :style="avatarStyle(`${rec.username}-${rec.recommended_user_id}`)"
          >
            {{ rec.username[0].toUpperCase() }}
          </RouterLink>

          <div class="identity">
            <RouterLink
              :to="`/users/${rec.recommended_user_id}`"
              class="username"
            >
              {{ rec.username }}
            </RouterLink>

            <p>{{ rec.email }}</p>
          </div>
        </div>

        <p v-if="rec.bio" class="bio">
          {{ rec.bio }}
        </p>

        <p v-if="rec.explanation" class="explanation">
          {{ rec.explanation }}
        </p>

        <div class="card-footer">
          <span class="connection-chip">
            {{ rec.common_connections_count || 0 }} общих связей
          </span>

          <button
            type="button"
            class="follow-button"
            :disabled="followingId === rec.recommended_user_id"
            @click="followUser(rec.recommended_user_id)"
          >
            <span class="spark" aria-hidden="true">
              <i></i>
              <i></i>
              <i></i>
            </span>
            <span aria-hidden="true">♥</span>
            {{ followingId === rec.recommended_user_id ? "Подписываем" : "Подписаться" }}
          </button>
        </div>
      </article>
    </section>

    <section v-else class="empty-state">
      <div class="empty-icon" aria-hidden="true">↯</div>
      <h2>Пока нет рекомендаций</h2>
      <p>Можно пересчитать граф и проверить, появились ли новые связи.</p>
      <button
        type="button"
        class="refresh-button"
        :disabled="isRefreshing"
        @click="recalculateRecommendations"
      >
        <span aria-hidden="true">↻</span>
        Пересчитать
      </button>
    </section>
  </div>
</template>

<script setup>
import { onMounted, ref } from "vue";
import api from "../api/axios";
import { avatarStyle } from "../utils/avatarColor";

const recommendations = ref([]);
const error = ref("");
const isRefreshing = ref(false);
const followingId = ref(null);
const celebratingId = ref(null);

async function loadRecommendations() {
  error.value = "";

  try {
    const response = await api.get("/recommendations", {
      params: {
        limit: 20,
      },
    });
    recommendations.value = response.data;
  } catch (err) {
    error.value =
      err.response?.data?.detail || "Ошибка загрузки рекомендаций";
  }
}

async function recalculateRecommendations() {
  error.value = "";
  isRefreshing.value = true;

  try {
    await api.post("/recommendations/recalculate");
    await loadRecommendations();
  } catch (err) {
    error.value =
      err.response?.data?.detail || "Ошибка обновления рекомендаций";
  } finally {
    isRefreshing.value = false;
  }
}

async function followUser(userId) {
  error.value = "";
  followingId.value = userId;
  celebratingId.value = userId;

  try {
    await api.post(`/follow/${userId}`);

    window.setTimeout(() => {
      recommendations.value = recommendations.value.filter(
        rec => rec.recommended_user_id !== userId
      );

      if (celebratingId.value === userId) {
        celebratingId.value = null;
      }
    }, 420);
  } catch (err) {
    celebratingId.value = null;
    error.value =
      err.response?.data?.detail || "Ошибка подписки";
  } finally {
    followingId.value = null;
  }
}

onMounted(() => {
  loadRecommendations();
});
</script>

<style scoped>
.recommendations-page {
  display: flex;
  flex-direction: column;
  gap: 22px;
}

.page-hero {
  min-height: 210px;
  padding: clamp(24px, 4vw, 38px);
  border: 1px solid rgba(15, 23, 42, 0.08);
  border-radius: 8px;

  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;

  background:
    linear-gradient(135deg, rgba(16, 24, 40, 0.94), rgba(31, 41, 55, 0.9)),
    linear-gradient(90deg, rgba(225, 29, 72, 0.38), rgba(14, 165, 164, 0.34));
  color: #ffffff;
  box-shadow: 0 24px 60px rgba(16, 24, 40, 0.18);
}

.eyebrow {
  margin: 0 0 10px;
  color: #99f6e4;
  font-size: 12px;
  font-weight: 900;
  text-transform: uppercase;
}

h1 {
  margin: 0;
  font-size: clamp(36px, 7vw, 72px);
  line-height: 0.95;
}

.lead {
  max-width: 650px;
  margin: 16px 0 0;
  color: rgba(255, 255, 255, 0.82);
  font-size: 17px;
  line-height: 1.55;
}

.refresh-button,
.follow-button {
  min-height: 44px;
  border: none;
  border-radius: 999px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  font-weight: 900;
}

.refresh-button {
  flex-shrink: 0;
  padding: 0 18px;
  background: #ffffff;
  color: #101828;
  box-shadow: 0 14px 28px rgba(16, 24, 40, 0.18);
}

.recommendations-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 18px;
}

.recommendation-card {
  position: relative;
  padding: 22px;
  border: 1px solid rgba(15, 23, 42, 0.09);
  border-radius: 8px;
  overflow: hidden;

  display: flex;
  flex-direction: column;
  gap: 18px;

  background: rgba(255, 255, 255, 0.9);
  box-shadow: 0 18px 42px rgba(16, 24, 40, 0.09);
  transition:
    transform 0.22s ease,
    border-color 0.22s ease,
    box-shadow 0.22s ease;
}

.recommendation-card:hover {
  transform: translateY(-3px);
  border-color: rgba(14, 165, 164, 0.35);
  box-shadow: 0 24px 52px rgba(16, 24, 40, 0.12);
}

.recommendation-card.celebrating {
  animation: card-like 0.42s ease both;
}

.card-top {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  align-items: center;
  gap: 14px;
}

.avatar {
  width: 54px;
  height: 54px;
  border-radius: 16px;

  display: inline-flex;
  align-items: center;
  justify-content: center;

  color: #ffffff;
  font-size: 22px;
  font-weight: 950;
  box-shadow: 0 14px 28px rgba(14, 165, 164, 0.22);
}

.identity {
  min-width: 0;
}

.username {
  display: inline-block;
  max-width: 100%;
  overflow: hidden;
  color: #101828;
  font-size: 19px;
  font-weight: 950;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.identity p {
  margin: 4px 0 0;
  overflow: hidden;
  color: #667085;
  font-size: 14px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.bio,
.explanation {
  margin: 0;
  line-height: 1.52;
}

.bio {
  color: #344054;
}

.explanation {
  min-height: 46px;
  padding: 12px;
  border: 1px solid rgba(79, 70, 229, 0.12);
  border-radius: 8px;
  background: rgba(79, 70, 229, 0.06);
  color: #3730a3;
  font-size: 14px;
  font-weight: 750;
}

.card-footer {
  margin-top: auto;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.connection-chip {
  min-height: 34px;
  padding: 8px 11px;
  border-radius: 999px;
  display: inline-flex;
  align-items: center;
  background: #f2f4f7;
  color: #475467;
  font-size: 13px;
  font-weight: 850;
}

.follow-button {
  position: relative;
  padding: 0 16px;
  background: #101828;
  color: #ffffff;
  box-shadow: 0 14px 28px rgba(16, 24, 40, 0.18);
}

.spark {
  position: absolute;
  inset: 0;
  pointer-events: none;
}

.spark i {
  position: absolute;
  left: 50%;
  top: 50%;
  width: 7px;
  height: 7px;
  border-radius: 999px;
  opacity: 0;
  background: #fb7185;
}

.celebrating .spark i {
  animation: spark 0.5s ease-out both;
}

.spark i:nth-child(1) {
  --x: -25px;
  --y: -28px;
}

.spark i:nth-child(2) {
  --x: 4px;
  --y: -36px;
  animation-delay: 0.04s;
}

.spark i:nth-child(3) {
  --x: 28px;
  --y: -21px;
  animation-delay: 0.08s;
}

.empty-state {
  min-height: 280px;
  padding: 34px;
  border: 1px dashed rgba(15, 23, 42, 0.18);
  border-radius: 8px;

  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;

  background: rgba(255, 255, 255, 0.76);
  text-align: center;
}

.empty-icon {
  width: 56px;
  height: 56px;
  border-radius: 18px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: #101828;
  color: #ffffff;
  font-size: 26px;
  font-weight: 950;
}

.empty-state h2 {
  margin: 0;
  color: #101828;
}

.empty-state p {
  max-width: 430px;
  margin: 0;
  color: #667085;
}

@keyframes spark {
  0% {
    opacity: 0;
    transform: translate(-50%, -50%) scale(0.3);
  }

  20% {
    opacity: 1;
  }

  100% {
    opacity: 0;
    transform: translate(calc(-50% + var(--x)), calc(-50% + var(--y))) scale(1);
  }
}

@keyframes card-like {
  0% {
    transform: translateY(0) scale(1);
  }

  50% {
    transform: translateY(-4px) scale(1.015);
    border-color: rgba(225, 29, 72, 0.34);
  }

  100% {
    transform: translateY(0) scale(1);
  }
}

@media (max-width: 740px) {
  .page-hero {
    align-items: flex-start;
    flex-direction: column;
  }

  .refresh-button {
    align-self: flex-start;
  }
}

@media (max-width: 480px) {
  .recommendations-grid {
    grid-template-columns: 1fr;
  }

  .card-footer {
    align-items: flex-start;
    flex-direction: column;
  }
}
</style>
