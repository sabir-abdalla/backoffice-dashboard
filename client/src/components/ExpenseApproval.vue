<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { apiGet, apiPatch, errorMessage } from '../composables/useApi'
import { formatDate, formatYen } from '../lib/format'
import type { Expense } from '../types'

const { t, locale } = useI18n()
const PAGE_SIZE = 50

const rows = ref<Expense[]>([])
const offset = ref(0)
const hasMore = ref(true)
const loading = ref(false)
const busyId = ref<number | null>(null)
const error = ref<string | null>(null)

async function loadMore(reset = false) {
  if (loading.value) return
  if (reset) {
    rows.value = []
    offset.value = 0
    hasMore.value = true
  }
  if (!hasMore.value) return

  loading.value = true
  error.value = null
  try {
    const page = await apiGet<Expense[]>(
      `/expenses/pending?limit=${PAGE_SIZE}&offset=${offset.value}`
    )
    rows.value = reset ? page : [...rows.value, ...page]
    offset.value += page.length
    hasMore.value = page.length === PAGE_SIZE
  } catch (loadError) {
    error.value = errorMessage(loadError)
  } finally {
    loading.value = false
  }
}

async function act(id: number, action: 'approve' | 'reject') {
  if (busyId.value !== null) return
  busyId.value = id
  error.value = null
  try {
    await apiPatch<Expense>(`/expenses/${id}/approve?action=${action}`)
    // The row leaves the pending list, so the next offset shifts back by one.
    rows.value = rows.value.filter((row) => row.id !== id)
    offset.value = Math.max(0, offset.value - 1)
  } catch (updateError) {
    error.value = errorMessage(updateError)
  } finally {
    busyId.value = null
  }
}

onMounted(() => {
  void loadMore(true)
})
</script>

<template>
  <section class="card">
    <h2>{{ t('expenseTool.title') }}</h2>

    <p v-if="error" class="error" role="alert" aria-live="polite">{{ error }}</p>
    <p v-if="!loading && rows.length === 0" class="empty">{{ t('expenseTool.empty') }}</p>

    <table v-else>
      <thead>
        <tr>
          <th>ID</th>
          <th>{{ t('expenseTool.category') }}</th>
          <th class="numeric">{{ t('expenseTool.amount') }}</th>
          <th>{{ t('expenseTool.date') }}</th>
          <th>{{ t('expenseTool.actions') }}</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="expense in rows" :key="expense.id">
          <td>{{ expense.id }}</td>
          <td>{{ expense.category }}</td>
          <td class="numeric">{{ formatYen(Number(expense.amount), locale) }}</td>
          <td>{{ formatDate(expense.submitted_date, locale) }}</td>
          <td class="actions">
            <button
              class="ok"
              type="button"
              :disabled="busyId !== null"
              @click="act(expense.id, 'approve')"
            >
              {{ t('expenseTool.approve') }}
            </button>
            <button
              class="no"
              type="button"
              :disabled="busyId !== null"
              @click="act(expense.id, 'reject')"
            >
              {{ t('expenseTool.reject') }}
            </button>
          </td>
        </tr>
      </tbody>
    </table>

    <button
      v-if="hasMore && rows.length > 0"
      class="more"
      type="button"
      :disabled="loading"
      @click="loadMore()"
    >
      {{ loading ? t('app.loading') : t('expenseTool.loadMore') }}
    </button>
  </section>
</template>

<style scoped>
.card {
  background: #fff;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.08);
}
h2 {
  margin: 0 0 12px;
  font-size: 15px;
  font-weight: 600;
  color: #475569;
}
table {
  width: 100%;
  border-collapse: collapse;
  font-size: 14px;
}
th,
td {
  text-align: left;
  padding: 6px 8px;
  border-bottom: 1px solid #eee;
}
th {
  color: #64748b;
  font-weight: 600;
}
.numeric {
  text-align: right;
  font-variant-numeric: tabular-nums;
}
.actions {
  white-space: nowrap;
}
button {
  padding: 4px 10px;
  border: 0;
  border-radius: 4px;
  cursor: pointer;
  margin-right: 4px;
}
button:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}
.ok {
  background: #16a34a;
  color: #fff;
}
.no {
  background: #dc2626;
  color: #fff;
}
.more {
  margin-top: 14px;
  padding: 8px 16px;
  border: 1px solid #cbd5e1;
  background: #fff;
  border-radius: 6px;
  cursor: pointer;
}
.error {
  color: #b91c1c;
  font-size: 13px;
  margin: 0 0 12px;
}
.empty {
  color: #64748b;
  font-size: 14px;
  margin: 0;
}
</style>
