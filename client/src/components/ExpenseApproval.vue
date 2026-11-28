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

    <div v-if="!loading && rows.length === 0" class="empty">
      <p>{{ t('expenseTool.empty') }}</p>
      <button class="ghost" type="button" @click="loadMore(true)">
        {{ t('expenseTool.refresh') }}
      </button>
    </div>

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
      class="ghost more"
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
  padding: 24px;
  background: var(--surface);
  border-radius: var(--radius);
  box-shadow: var(--shadow-1);
}

h2 {
  margin: 8px 0 16px;
  font-size: 15px;
  font-weight: 600;
  line-height: 1.2;
  color: var(--text-muted);
}

table {
  width: 100%;
  border-collapse: collapse;
  font-size: 14px;
}

th,
td {
  padding: 10px 8px;
  border-bottom: 1px solid var(--border);
  text-align: left;
}

th {
  color: var(--text-muted);
  font-weight: 600;
}

.numeric {
  text-align: right;
  font-variant-numeric: tabular-nums;
}

.actions {
  display: flex;
  gap: 8px;
  white-space: nowrap;
}

button {
  padding: 6px 12px;
  border: 1px solid transparent;
  border-radius: 6px;
  font: inherit;
  cursor: pointer;
}

button:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.ok {
  border-color: var(--success-border);
  background: var(--success-soft);
  color: var(--success);
}

.no {
  border-color: var(--danger-border);
  background: var(--danger-soft);
  color: var(--danger);
}

.ghost {
  border-color: var(--accent-border);
  background: var(--accent-soft);
  color: var(--accent);
  padding: 10px 20px;
}

.more {
  margin-top: 20px;
}

.error {
  margin: 0 0 16px;
  color: var(--danger);
  font-size: 13px;
  text-align: left;
}

.empty {
  display: grid;
  justify-items: start;
  gap: 12px;
  padding: 8px 0;
}

.empty p {
  margin: 0;
  color: var(--text-subtle);
  font-size: 14px;
}
</style>
