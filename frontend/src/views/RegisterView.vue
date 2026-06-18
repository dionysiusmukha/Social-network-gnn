<template>
  <div class="card">
    <h1>Регистрация</h1>

    <form @submit.prevent="register">
      <input
        v-model="form.username"
        type="text"
        placeholder="Username"
        required
      />

      <input
        v-model="form.email"
        type="email"
        placeholder="Email"
        required
      />

      <input
        v-model="form.password"
        type="password"
        placeholder="Password"
        required
      />

      <button type="submit">
        Зарегистрироваться
      </button>
    </form>

    <p v-if="error" class="error">
      {{ error }}
    </p>

    <p v-if="success" class="success">
      Пользователь создан. Можно войти.
    </p>
  </div>
</template>

<script setup>
import { reactive, ref } from "vue";
import { useRouter } from "vue-router";
import api from "../api/axios";

const router = useRouter();

const form = reactive({
  username: "",
  email: "",
  password: "",
});

const error = ref("");
const success = ref(false);

async function register() {
  error.value = "";
  success.value = false;

  try {
    await api.post("/auth/register", form);

    success.value = true;

    setTimeout(() => {
      router.push("/login");
    }, 700);
  } catch (err) {
    error.value =
      err.response?.data?.detail || "Ошибка регистрации";
  }
}
</script>

<style scoped>
.card {
  max-width: 420px;
  margin: 0 auto;
  padding: 28px;
  background: white;
  border-radius: 16px;
  border: 1px solid #e5e7eb;
}

h1 {
  margin-top: 0;
}

form {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

input {
  padding: 12px 14px;
  border: 1px solid #d1d5db;
  border-radius: 10px;
  font-size: 15px;
}

button {
  padding: 12px 14px;
  border: none;
  border-radius: 10px;
  background: #111827;
  color: white;
  font-size: 15px;
}

.error {
  color: #dc2626;
}

.success {
  color: #16a34a;
}
</style>

<style scoped>
.card {
  max-width: 460px;
  padding: 30px;
  border: 1px solid rgba(15, 23, 42, 0.08) !important;
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.92) !important;
  color: #101828 !important;
  box-shadow: 0 24px 58px rgba(16, 24, 40, 0.12);
}

h1 {
  margin: 0 0 18px;
  color: #101828 !important;
  font-size: 38px;
  line-height: 1;
}

form {
  gap: 12px;
}

input {
  padding: 14px 16px;
  border: 1px solid rgba(15, 23, 42, 0.1) !important;
  border-radius: 8px;
  background: #ffffff !important;
  color: #101828 !important;
}

input:focus {
  outline: none;
  border-color: rgba(14, 165, 164, 0.5) !important;
  box-shadow: 0 0 0 4px rgba(14, 165, 164, 0.12);
}

button {
  min-height: 44px;
  border-radius: 999px;
  background: #101828;
  font-weight: 900;
  box-shadow: 0 12px 24px rgba(16, 24, 40, 0.16);
}

.success {
  color: #0f766e;
  font-weight: 850;
}
</style>
