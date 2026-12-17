<template>
  <div class="fill-page" style="height:100%">
    <div class="page-card" style="flex:1 1 auto;display:flex;flex-direction:column;min-height:0">
      <h3 class="page-title">我的资料</h3>
      <p class="tip">维护本人基础信息与头像；修改密码后当前登录立即失效，需要使用新密码重新登录平台。</p>

      <div class="profile-layout">
        <div class="panel avatar-panel">
          <div class="panel-title">头像预览</div>
          <div class="avatar-preview">
            <el-avatar :size="112" fit="cover" :src="previewSrc">
              {{ (form.real_name || form.username || '账').slice(0, 1) }}
            </el-avatar>
            <div class="avatar-type-tag">当前方式：{{ typeLabel }}</div>
          </div>
        </div>

        <div class="panel info-panel">
          <el-tabs v-model="activeTab" class="info-tabs">
            <el-tab-pane label="个人资料" name="profile">
              <el-form :model="form" label-width="88px" size="small">
                <el-row :gutter="14">
                  <el-col :span="8"><el-form-item label="账号"><el-input :model-value="form.username" disabled /></el-form-item></el-col>
                  <el-col :span="8"><el-form-item label="角色"><el-input :model-value="form.role_display" disabled /></el-form-item></el-col>
                  <el-col :span="8"><el-form-item label="姓名"><el-input v-model="form.real_name" :disabled="!canEdit" /></el-form-item></el-col>
                  <el-col :span="8"><el-form-item label="性别">
                    <el-select v-model="form.gender" clearable style="width:100%" :disabled="!canEdit">
                      <el-option v-for="g in genderOptions" :key="g.value" :label="g.label" :value="g.value" />
                    </el-select>
                  </el-form-item></el-col>
                  <el-col :span="8"><el-form-item label="电话"><el-input v-model="form.phone" :disabled="!canEdit" /></el-form-item></el-col>
                  <el-col :span="8"><el-form-item label="电子邮箱"><el-input v-model="form.email" :disabled="!canEdit" /></el-form-item></el-col>
                  <el-col :span="8"><el-form-item label="出生日期">
                    <el-date-picker v-model="form.birth_date" type="date" value-format="YYYY-MM-DD" style="width:100%" :disabled="!canEdit" />
                  </el-form-item></el-col>
                  <el-col :span="8"><el-form-item label="民族"><el-input v-model="form.ethnicity" :disabled="!canEdit" /></el-form-item></el-col>
                  <el-col :span="8"><el-form-item label="籍贯"><el-input v-model="form.native_place" :disabled="!canEdit" /></el-form-item></el-col>
                  <el-col :span="8"><el-form-item label="毕业院校"><el-input v-model="form.school" :disabled="!canEdit" /></el-form-item></el-col>
                  <el-col :span="8"><el-form-item label="教育程度">
                    <el-select v-model="form.education_level" clearable style="width:100%" :disabled="!canEdit">
                      <el-option v-for="e in educationOptions" :key="e.value" :label="e.label" :value="e.value" />
                    </el-select>
                  </el-form-item></el-col>
                  <el-col :span="8"><el-form-item label="主修专业"><el-input v-model="form.major" :disabled="!canEdit" /></el-form-item></el-col>
                </el-row>
                <el-row :gutter="14">
                  <el-col :span="24"><el-form-item label="备注信息">
                    <el-input v-model="form.remark" type="textarea" :rows="2" :disabled="!canEdit" />
                  </el-form-item></el-col>
                </el-row>
              </el-form>
            </el-tab-pane>

            <el-tab-pane label="系统头像" name="system">
              <div class="avatar-grid">
                <div v-for="opt in systemOptions" :key="opt.value" class="avatar-choice"
                     :class="{ active: form.avatar_type === 'system' && form.system_avatar === opt.value, disabled: !canEdit }"
                     @click="chooseSystem(opt.value)">
                  <el-avatar :size="48" :src="opt.url" />
                </div>
              </div>
            </el-tab-pane>

            <el-tab-pane label="头像上传" name="upload">
              <el-upload :auto-upload="false" :show-file-list="false" accept="image/*"
                         :disabled="!canEdit" :on-change="onUploadChange">
                <el-button type="primary" plain size="small" :disabled="!canEdit">选择图片</el-button>
              </el-upload>
              <div class="upload-hint">支持 JPG / PNG，建议 1:1 正方形，不超过 2MB</div>
              <div v-if="uploadPreview" class="upload-preview-note">已选择新图片，点击底部「保存头像」生效。</div>
            </el-tab-pane>

            <el-tab-pane label="头像链接" name="link">
              <el-input v-model="linkInput" size="small" placeholder="https://example.com/avatar.png" :disabled="!canEdit" />
              <el-button size="small" style="margin-top:8px" :disabled="!canEdit" @click="applyLink">应用链接</el-button>
              <div class="upload-hint">应用后点击底部「保存头像」生效。</div>
            </el-tab-pane>

            <el-tab-pane label="修改密码" name="password">
              <el-form ref="pwdRef" :model="pwdForm" :rules="pwdRules" label-width="110px" size="small">
                <el-form-item label="原密码" prop="old_password">
                  <el-input v-model="pwdForm.old_password" type="password" show-password autocomplete="off" />
                </el-form-item>
                <el-form-item label="新密码" prop="password">
                  <el-input v-model="pwdForm.password" type="password" show-password autocomplete="new-password" />
                </el-form-item>
                <el-form-item label="确认新密码" prop="password2">
                  <el-input v-model="pwdForm.password2" type="password" show-password autocomplete="new-password" />
                </el-form-item>
              </el-form>
            </el-tab-pane>
          </el-tabs>

          <div class="form-actions footer-actions">
            <template v-if="activeTab === 'profile'">
              <el-button v-if="canEdit" type="primary" :loading="saving" @click="saveProfile">保存资料</el-button>
              <span v-else class="read-only-tip">当前角色未授予编辑权限，仅可查看，无法修改。</span>
            </template>
            <template v-else-if="isAvatarTab">
              <el-button v-if="canEdit" type="primary" :loading="saving" @click="saveAvatar">保存头像</el-button>
              <span v-else class="read-only-tip">当前角色未授予编辑权限，仅可查看，无法修改。</span>
            </template>
            <template v-else>
              <el-button type="danger" :loading="changing" @click="changePwd">确认修改并重新登录</el-button>
              <span class="pwd-tip">修改成功后会退出当前账号的全部登录会话。</span>
            </template>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { api } from '../api'
import { useUserStore } from '../stores/user'

const store = useUserStore()
const route = useRoute()
const router = useRouter()

// 按钮显隐严格按角色授权；菜单未加载时给管理员兜底，避免按钮短暂消失
const myPerm = computed(() => store.menuPerm(route.path))
const fallbackAdmin = computed(() => !store.myMenus.length && store.isAdmin)
const canEdit = computed(() => myPerm.value.can_edit || fallbackAdmin.value)

const genderOptions = [
  { value: 'male', label: '男' },
  { value: 'female', label: '女' },
  { value: 'other', label: '其他' },
]
const educationOptions = [
  { value: 'doctor', label: '博士' },
  { value: 'master', label: '硕士' },
  { value: 'bachelor', label: '本科' },
  { value: 'college', label: '大专' },
  { value: 'highschool', label: '高中' },
  { value: 'other', label: '其他' },
]

const defaultSystemOptions = ['avatar-1', 'avatar-2', 'avatar-3', 'avatar-4', 'avatar-5', 'avatar-6']
  .map(value => ({ value, label: `头像 ${value.slice(-1)}`, url: `/static/avatars/${value}.svg` }))

const form = reactive({
  username: '', role_display: '', real_name: '', gender: '', phone: '', email: '',
  birth_date: null, ethnicity: '', native_place: '', school: '', major: '',
  education_level: '', remark: '', avatar_type: 'system', system_avatar: 'avatar-1',
  avatar_link: '', avatar_display: '/static/avatars/avatar-1.svg',
})
const systemOptions = ref(defaultSystemOptions)
const activeTab = ref('profile')
const linkInput = ref('')
const avatarFile = ref(null)
const uploadPreview = ref('')
const saving = ref(false)

const isAvatarTab = computed(() => ['system', 'upload', 'link'].includes(activeTab.value))
const typeLabel = computed(() => ({
  system: '系统头像', upload: '头像上传', link: '头像链接',
}[form.avatar_type] || '系统头像'))

const previewSrc = computed(() => {
  if (form.avatar_type === 'upload') return uploadPreview.value || form.avatar_display
  if (form.avatar_type === 'link') return form.avatar_link || form.avatar_display
  const opt = systemOptions.value.find(o => o.value === form.system_avatar)
  return opt?.url || '/static/avatars/avatar-1.svg'
})

async function loadProfile() {
  const data = await api.profile()
  if (data.system_avatar_options?.length) systemOptions.value = data.system_avatar_options
  Object.assign(form, {
    username: data.username || '', role_display: data.role_display || '',
    real_name: data.real_name || '', gender: data.gender || '', phone: data.phone || '',
    email: data.email || '', birth_date: data.birth_date || null,
    ethnicity: data.ethnicity || '', native_place: data.native_place || '',
    school: data.school || '', major: data.major || '',
    education_level: data.education_level || '', remark: data.remark || '',
    avatar_type: data.avatar_type || 'system', system_avatar: data.system_avatar || 'avatar-1',
    avatar_link: data.avatar_link || '', avatar_display: data.avatar_display || '',
  })
  linkInput.value = form.avatar_link
  avatarFile.value = null
  uploadPreview.value = ''
}

function chooseSystem(value) {
  if (!canEdit.value) return
  form.avatar_type = 'system'
  form.system_avatar = value
}

function onUploadChange(uploadFile) {
  if (!canEdit.value) return
  const raw = uploadFile.raw
  if (!raw) return
  if (!raw.type.startsWith('image/')) {
    ElMessage.warning('请选择图片文件')
    return
  }
  if (raw.size > 2 * 1024 * 1024) {
    ElMessage.warning('图片不能超过 2MB')
    return
  }
  avatarFile.value = raw
  if (uploadPreview.value) URL.revokeObjectURL(uploadPreview.value)
  uploadPreview.value = URL.createObjectURL(raw)
  form.avatar_type = 'upload'
}

function applyLink() {
  if (!canEdit.value) return
  const value = (linkInput.value || '').trim()
  if (!value) {
    ElMessage.warning('请填写头像链接')
    return
  }
  try {
    const url = new URL(value)
    if (!['http:', 'https:'].includes(url.protocol)) throw new Error('协议不支持')
  } catch (e) {
    ElMessage.warning('请输入有效的 http/https 图片链接')
    return
  }
  form.avatar_type = 'link'
  form.avatar_link = value
  ElMessage.success('头像链接已应用，点击底部「保存头像」生效')
}

async function postProfile(fields, file) {
  saving.value = true
  try {
    const payload = new FormData()
    fields.forEach(key => payload.append(key, form[key] ?? ''))
    if (file) payload.append('avatar', file)
    await api.updateProfile(payload)
    if (uploadPreview.value) URL.revokeObjectURL(uploadPreview.value)
    await store.refreshProfile()
    await loadProfile()
    return true
  } catch (e) {
    ElMessage.error('保存失败：' + JSON.stringify(e.response?.data || {}))
    return false
  } finally {
    saving.value = false
  }
}

async function saveProfile() {
  if (!canEdit.value) return
  const fields = ['email', 'phone', 'real_name', 'gender', 'birth_date',
    'ethnicity', 'native_place', 'school', 'major', 'education_level', 'remark']
  if (await postProfile(fields, null)) ElMessage.success('资料已保存')
}

async function saveAvatar() {
  if (!canEdit.value) return
  const fields = ['avatar_type', 'system_avatar', 'avatar_link']
  if (await postProfile(fields, avatarFile.value)) ElMessage.success('头像已保存')
}

const pwdRef = ref(null)
const pwdForm = reactive({ old_password: '', password: '', password2: '' })
const changing = ref(false)
const pwdRules = {
  old_password: [{ required: true, message: '请输入原密码', trigger: 'blur' }],
  password: [{ required: true, min: 6, message: '新密码至少 6 位', trigger: 'blur' }],
  password2: [
    { required: true, message: '请再次输入新密码', trigger: 'blur' },
    { validator: (rule, value, callback) => {
      if (value !== pwdForm.password) callback(new Error('两次输入的新密码不一致'))
      else callback()
    }, trigger: 'blur' },
  ],
}

async function changePwd() {
  const valid = await pwdRef.value.validate().catch(() => false)
  if (!valid) return
  changing.value = true
  try {
    await api.changePassword({ ...pwdForm })
    ElMessage.success('密码修改成功，请使用新密码重新登录')
    store.clearLocal()
    router.push('/login')
  } catch (e) {
    ElMessage.error('修改失败：' + JSON.stringify(e.response?.data || {}))
  } finally {
    changing.value = false
  }
}

onMounted(() => {
  if (route.query.tab === 'password') activeTab.value = 'password'
  loadProfile()
})
</script>

<style scoped>
.profile-layout { flex: 1 1 auto; min-height: 0; display: flex; gap: 16px; }
.panel { background: #fff; border: 1px solid #e4e7ed; border-radius: 6px; padding: 14px; min-height: 0; }
.avatar-panel { width: 240px; flex-shrink: 0; display: flex; flex-direction: column; }
.info-panel { flex: 1 1 auto; min-width: 0; display: flex; flex-direction: column; }
.panel-title { font-weight: 600; margin-bottom: 10px; }
.avatar-preview { text-align: center; padding: 12px 0; }
.avatar-type-tag { margin-top: 10px; color: #8492a6; font-size: 12px; }
.info-tabs { flex: 1 1 auto; min-height: 0; display: flex; flex-direction: column; }
.info-tabs :deep(.el-tabs__content) { flex: 1 1 auto; min-height: 0; overflow: hidden; }
.avatar-grid { display: grid; grid-template-columns: repeat(6, 1fr); gap: 10px; justify-items: center; padding: 10px 4px; }
.avatar-choice { padding: 4px; border: 2px solid transparent; border-radius: 50%; cursor: pointer; }
.avatar-choice.active { border-color: #409eff; }
.avatar-choice.disabled { opacity: .55; cursor: not-allowed; }
.upload-hint { color: #8492a6; font-size: 12px; margin-top: 8px; line-height: 1.5; }
.upload-preview-note { color: #409eff; font-size: 12px; margin-top: 6px; }
.form-actions { display: flex; align-items: center; gap: 14px; margin-top: 4px; }
.footer-actions { flex-shrink: 0; justify-content: flex-start; padding: 12px 0 0; border-top: 1px solid #ebeef5; margin-top: 8px; }
.pwd-tip { color: #e6a23c; font-size: 12px; }
.read-only-tip { color: #909399; font-size: 13px; }
</style>
