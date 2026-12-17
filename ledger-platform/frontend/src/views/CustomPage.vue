<template>
  <div class="fill-page" style="height:100%">
  <div class="page-card" style="flex:1 1 auto">
    <h3 class="page-title">{{ $route.meta.title || '自定义功能页面' }}</h3>
    <el-alert type="info" :closable="false" show-icon
      title="这是管理员新增的自定义菜单页面"
      description="该菜单由后台动态添加。若需要真正的业务功能，可以在此编写页面内容，或者把菜单的“对应页面”改为已有功能页。" />
    <p class="tip">当前路由编码：{{ $route.params.code }}</p>
  </div>
  </div>
</template>

<script setup>
</script>
