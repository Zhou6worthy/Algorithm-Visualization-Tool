<script setup lang="ts">
defineProps<{ kind: string; reason: string }>();
</script>

<template>
  <div class="missing-data" data-testid="missing-data">
    <strong>缺少必要数据</strong>
    <p>{{ reason }}</p>
    <p class="muted small">组件 <code>{{ kind }}</code> 没有自行猜测或伪造状态。</p>
  </div>
</template>
