<template>
  <button
    type="button"
    class="like-button"
    :class="{ active: liked, bursting: isBursting }"
    :aria-label="liked ? 'Убрать лайк' : 'Поставить лайк'"
    :title="liked ? 'Убрать лайк' : 'Поставить лайк'"
    @click="handleClick"
  >
    <span class="burst" aria-hidden="true">
      <span v-for="particle in particles" :key="`${burstKey}-${particle}`">
        ♥
      </span>
    </span>

    <span class="heart" aria-hidden="true">♥</span>
    <span class="count">{{ count }}</span>
  </button>
</template>

<script setup>
import { ref } from "vue";

const props = defineProps({
  liked: {
    type: Boolean,
    default: false,
  },
  count: {
    type: Number,
    default: 0,
  },
});

const emit = defineEmits(["toggle"]);

const particles = [1, 2, 3, 4, 5, 6];
const isBursting = ref(false);
const burstKey = ref(0);

function handleClick() {
  if (!props.liked) {
    burstKey.value += 1;
    isBursting.value = false;

    requestAnimationFrame(() => {
      isBursting.value = true;

      window.setTimeout(() => {
        isBursting.value = false;
      }, 620);
    });
  }

  emit("toggle");
}
</script>

<style scoped>
.like-button {
  position: relative;
  min-width: 74px;
  min-height: 40px;
  padding: 8px 12px;
  border: 1px solid rgba(225, 29, 72, 0.18);
  border-radius: 999px;
  overflow: visible;

  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 7px;

  background: #ffffff;
  color: #667085;
  box-shadow: 0 10px 20px rgba(225, 29, 72, 0.08);
}

.like-button:hover {
  border-color: rgba(225, 29, 72, 0.34);
  color: #be123c;
}

.like-button.active {
  background: #fff1f3;
  border-color: rgba(225, 29, 72, 0.28);
  color: #e11d48;
}

.heart {
  font-size: 18px;
  line-height: 1;
  transform-origin: center;
}

.count {
  min-width: 18px;
  text-align: right;
  color: inherit;
  font-size: 13px;
  font-weight: 900;
}

.burst {
  position: absolute;
  inset: 0;
  pointer-events: none;
}

.burst span {
  position: absolute;
  left: 50%;
  top: 50%;
  opacity: 0;
  color: #e11d48;
  font-size: 12px;
  transform: translate(-50%, -50%) scale(0.4);
}

.burst span:nth-child(1) {
  --x: -30px;
  --y: -32px;
}

.burst span:nth-child(2) {
  --x: -12px;
  --y: -42px;
}

.burst span:nth-child(3) {
  --x: 11px;
  --y: -40px;
}

.burst span:nth-child(4) {
  --x: 30px;
  --y: -28px;
}

.burst span:nth-child(5) {
  --x: -24px;
  --y: -12px;
}

.burst span:nth-child(6) {
  --x: 24px;
  --y: -11px;
}

.like-button.bursting .heart {
  animation: heart-pop 0.48s cubic-bezier(0.2, 1.5, 0.35, 1) both;
}

.like-button.bursting .burst span {
  animation: heart-burst 0.62s ease-out both;
}

.like-button.bursting .burst span:nth-child(2) {
  animation-delay: 0.03s;
}

.like-button.bursting .burst span:nth-child(3) {
  animation-delay: 0.05s;
}

.like-button.bursting .burst span:nth-child(4) {
  animation-delay: 0.07s;
}

.like-button.bursting .burst span:nth-child(5) {
  animation-delay: 0.02s;
}

.like-button.bursting .burst span:nth-child(6) {
  animation-delay: 0.04s;
}

@keyframes heart-pop {
  0% {
    transform: scale(0.82);
  }

  55% {
    transform: scale(1.38);
  }

  100% {
    transform: scale(1);
  }
}

@keyframes heart-burst {
  0% {
    opacity: 0;
    transform: translate(-50%, -50%) scale(0.4);
  }

  20% {
    opacity: 1;
  }

  100% {
    opacity: 0;
    transform: translate(calc(-50% + var(--x)), calc(-50% + var(--y))) scale(1);
  }
}
</style>
