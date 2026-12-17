<template>
  <div class="login-page">
    <div class="login-card">
      <h1>记账平台</h1>
      <div class="sub">Ledger Platform · 多账号记账与统计</div>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="0" @keyup.enter="submit">
        <el-form-item prop="username">
          <el-input v-model="form.username" placeholder="账号" size="large" prefix-icon="User" />
        </el-form-item>
        <el-form-item prop="password">
          <el-input v-model="form.password" type="password" placeholder="密码" size="large" prefix-icon="Lock" show-password />
        </el-form-item>
        <el-button type="primary" size="large" style="width:100%" :loading="loading" @click="submit">登录</el-button>
      </el-form>
      <p class="tip">管理员新建的账号：请输入账号与发给你的激活码登录，首次登录后需自行设置密码。</p>
      <el-divider>还没有账号？</el-divider>
      <el-button text type="primary" style="width:100%" @click="showRegister = true">注册只读账号</el-button>
      <p class="tip">自助注册账号可直接设置密码，默认为「账单操作员」，登录后即可管理本人新增的账单。</p>
    </div>

    <el-dialog v-model="showRegister" title="注册账号" width="420px">
      <el-form ref="regRef" :model="reg" :rules="regRules" label-width="80px">
        <el-form-item label="账号" prop="username"><el-input v-model="reg.username" /></el-form-item>
        <el-form-item label="邮箱"><el-input v-model="reg.email" /></el-form-item>
        <el-form-item label="手机号"><el-input v-model="reg.phone" /></el-form-item>
        <el-form-item label="密码" prop="password"><el-input v-model="reg.password" type="password" show-password /></el-form-item>
        <el-form-item label="确认密码" prop="password2"><el-input v-model="reg.password2" type="password" show-password /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showRegister = false">取消</el-button>
        <el-button type="primary" :loading="regLoading" @click="doRegister">注册</el-button>
      </template>
    </el-dialog>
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
const form = reactive({ username: '', password: '' })
const rules = {
  username: [{ required: true, message: '请输入账号', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码或激活码', trigger: 'blur' }],
}
const loading = ref(false)

async function submit() {
  await formRef.value.validate()
  loading.value = true
  try {
    const data = await api.login(form.username, form.password)
    store.setLogin(data)
    if (data.must_set_password) {
      ElMessage.info('请先设置你的登录密码')
      router.push('/set-password')
    } else {
      ElMessage.success('登录成功')
      router.push('/dashboard')
    }
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '登录失败')
  } finally {
    loading.value = false
  }
}

const showRegister = ref(false)
const regRef = ref()
const reg = reactive({ username: '', email: '', phone: '', password: '', password2: '' })
const regRules = {
  username: [{ required: true, message: '请输入账号', trigger: 'blur' }],
  password: [{ required: true, min: 6, message: '至少6位', trigger: 'blur' }],
  password2: [{ required: true, message: '请确认密码', trigger: 'blur' }],
}
const regLoading = ref(false)

async function doRegister() {
  await regRef.value.validate()
  if (reg.password !== reg.password2) return ElMessage.error('两次密码不一致')
  regLoading.value = true
  try {
    await api.register(reg)
    ElMessage.success('注册成功，请联系管理员授权')
    showRegister.value = false
  } catch (e) {
    ElMessage.error('注册失败：' + JSON.stringify(e.response?.data || {}))
  } finally {
    regLoading.value = false
  }
}
</script>
