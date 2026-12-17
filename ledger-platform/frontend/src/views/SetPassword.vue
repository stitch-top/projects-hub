<template>
  <div class="login-page">
    <div class="login-card">
      <h1>设置登录密码</h1>
      <div class="sub">首次登录 · 密码由本人设置，管理员无法查看或代设</div>
      <el-alert type="warning" :closable="false" show-icon style="margin-bottom:18px;text-align:left">
        为保护账号安全，请设置一个仅你自己知道的密码。设置完成后，本次登录使用的激活码立即失效。
      </el-alert>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="0" @keyup.enter="submit">
        <el-form-item prop="password">
          <el-input v-model="form.password" type="password" placeholder="设置密码（至少6位）" size="large" prefix-icon="Lock" show-password />
        </el-form-item>
        <el-form-item prop="password2">
          <el-input v-model="form.password2" type="password" placeholder="再次输入密码" size="large" prefix-icon="Lock" show-password />
        </el-form-item>
        <el-button type="primary" size="large" style="width:100%" :loading="loading" @click="submit">确认设置并进入</el-button>
      </el-form>
      <el-button text type="danger" style="width:100%;margin-top:8px" @click="logout">退出登录</el-button>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { api } from '../api'
import { useUserStore } from '../stores/user'

const router = useRouter()
const store = useUserStore()
const formRef = ref()
const form = reactive({ password: '', password2: '' })
const rules = {
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码至少6位', trigger: 'blur' },
  ],
  password2: [{ required: true, message: '请再次输入密码', trigger: 'blur' }],
}
const loading = ref(false)

async function submit() {
  await formRef.value.validate()
  if (form.password !== form.password2) return ElMessage.error('两次输入的密码不一致')
  loading.value = true
  try {
    await api.setPassword({ password: form.password, password2: form.password2 })
    await store.refreshProfile()
    ElMessage.success('密码设置成功')
    router.push('/dashboard')
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '设置失败')
  } finally {
    loading.value = false
  }
}

function logout() {
  store.logout()
  router.push('/login')
}
</script>
