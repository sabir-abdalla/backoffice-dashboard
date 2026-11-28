<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { apiGet, errorMessage } from './composables/useApi'
import PayrollStackedBar from './components/charts/PayrollStackedBar.vue'
import HeadcountTurnoverLine from './components/charts/HeadcountTurnoverLine.vue'
import NationalityDonut from './components/charts/NationalityDonut.vue'
import MoneyFlowSankey from './components/charts/MoneyFlowSankey.vue'
import ExpenseHeatmap from './components/charts/ExpenseHeatmap.vue'
import PayrollTool from './components/PayrollTool.vue'
import ExpenseApproval from './components/ExpenseApproval.vue'
import type {
  Department,
  HeadcountPoint,
  HeatmapCell,
  MoneyFlow,
  NationalitySlice,
  PayrollBar,
  PayrollRow
} from './types'

const { t, te, locale } = useI18n()

function currentFiscalYear(): number {
  const now = new Date()
  return now.getMonth() >= 3 ? now.getFullYear() : now.getFullYear() - 1
}

const baseFiscalYear = currentFiscalYear()
const yearOptions = [baseFiscalYear - 2, baseFiscalYear - 1, baseFiscalYear]

const fiscalYear = ref(baseFiscalYear)
const departmentId = ref<number | null>(null)
const departments = ref<Department[]>([])

const payrollRows = ref<PayrollRow[]>([])
const headcount = ref<HeadcountPoint[]>([])
const nationality = ref<NationalitySlice[]>([])
const moneyFlow = ref<MoneyFlow>({ nodes: [], links: [] })
const heatmap = ref<HeatmapCell[]>([])

const loading = ref(false)
const error = ref<string | null>(null)

let requestId = 0

const payrollBars = computed<PayrollBar[]>(() =>
  payrollRows.value.map((row) => ({
    department: locale.value === 'ja' ? row.name_ja : row.name_en,
    base: row.base,
    overtime: row.overtime,
    bonus: row.bonus,
    social: row.social
  }))
)

const moneyFlowDisplay = computed<MoneyFlow>(() => ({
  nodes: moneyFlow.value.nodes.map((node) => ({
    key: node.key,
    name: te(`sankey.${node.key}`) ? t(`sankey.${node.key}`) : node.name
  })),
  links: moneyFlow.value.links
}))

async function loadAll() {
  const id = ++requestId
  const year = fiscalYear.value
  const department = departmentId.value
  const departmentFilter = department === null ? '' : `&department_id=${department}`
  const departmentOnly = department === null ? '' : `?department_id=${department}`

  loading.value = true
  try {
    const [payrollPage, headcountPage, nationalityPage, flowPage, heatmapPage] =
      await Promise.all([
        apiGet<PayrollRow[]>(
          `/payroll/stacked?fiscal_year=${year}${departmentFilter}`
        ),
        apiGet<HeadcountPoint[]>(`/headcount-turnover?fiscal_year=${year}`),
        apiGet<NationalitySlice[]>(
          `/nationality-distribution${departmentOnly}`
        ),
        apiGet<MoneyFlow>(`/money-flow?fiscal_year=${year}`),
        apiGet<HeatmapCell[]>(`/expense-heatmap?fiscal_year=${year}`)
      ])
    if (id !== requestId) return
    payrollRows.value = payrollPage
    headcount.value = headcountPage
    nationality.value = nationalityPage
    moneyFlow.value = flowPage
    heatmap.value = heatmapPage
    error.value = null
  } catch (loadError) {
    if (id !== requestId) return
    error.value = errorMessage(loadError)
  } finally {
    if (id === requestId) loading.value = false
  }
}

watch(fiscalYear, loadAll)
watch(departmentId, loadAll)
watch(
  locale,
  (value) => {
    document.documentElement.lang = value
  },
  { immediate: true }
)

onMounted(async () => {
  try {
    departments.value = await apiGet<Department[]>('/departments')
  } catch (loadError) {
    error.value = errorMessage(loadError)
  }
  await loadAll()
})
</script>

<template>
  <header>
    <div class="headline">
      <h1>{{ t('title') }}</h1>
      <span v-if="loading" class="loading" role="status">{{ t('app.loading') }}</span>
    </div>
    <div class="controls">
      <label>
        {{ t('fiscalYear') }}
        <select v-model="fiscalYear">
          <option v-for="year in yearOptions" :key="year" :value="year">{{ year }}</option>
        </select>
      </label>
      <label>
        {{ t('department') }}
        <select v-model="departmentId">
          <option :value="null">{{ t('allDepartments') }}</option>
          <option v-for="department in departments" :key="department.id" :value="department.id">
            {{ locale === 'ja' ? department.name_ja : department.name_en }}
          </option>
        </select>
      </label>
      <button class="lang" type="button" @click="locale = locale === 'en' ? 'ja' : 'en'">
        {{ locale === 'en' ? '日本語' : 'English' }}
      </button>
    </div>
  </header>

  <main :aria-busy="loading">
    <div v-if="error" class="banner" role="alert">
      <span>{{ t('app.error') }} — {{ error }}</span>
      <button class="retry" type="button" @click="loadAll">{{ t('app.retry') }}</button>
    </div>

    <section class="panel">
      <h2>{{ t('payroll.title') }}</h2>
      <PayrollStackedBar
        :key="`payroll-${locale}`"
        :data="payrollBars"
        :loading="loading"
        @reload="loadAll"
      />
    </section>

    <section class="panel">
      <h2>{{ t('headcount.title') }}</h2>
      <HeadcountTurnoverLine
        :key="`headcount-${locale}`"
        :data="headcount"
        :loading="loading"
        @reload="loadAll"
      />
    </section>

    <section class="panel">
      <h2>{{ t('nationality.title') }}</h2>
      <NationalityDonut
        :key="`nationality-${locale}`"
        :data="nationality"
        :loading="loading"
        @reload="loadAll"
      />
    </section>

    <section class="panel full">
      <h2>{{ t('sankey.title') }}</h2>
      <MoneyFlowSankey
        :key="`flow-${locale}`"
        :data="moneyFlowDisplay"
        :loading="loading"
        @reload="loadAll"
      />
    </section>

    <section class="panel full">
      <h2>{{ t('heatmap.title') }}</h2>
      <ExpenseHeatmap
        :key="`heatmap-${locale}`"
        :data="heatmap"
        :loading="loading"
        @reload="loadAll"
      />
    </section>

    <div class="tools">
      <PayrollTool />
      <ExpenseApproval />
    </div>
  </main>
</template>

<style>
:root {
  color-scheme: light dark;
  --bg: #f1f5f9;
  --surface: #ffffff;
  --surface-soft: #f8fafc;
  --text: #0f172a;
  --text-muted: #475569;
  --text-subtle: #64748b;
  --border: #e2e8f0;
  --accent: #1d4ed8;
  --accent-soft: #eff6ff;
  --accent-border: #bfdbfe;
  --danger: #b91c1c;
  --danger-soft: #fef2f2;
  --danger-border: #fecaca;
  --success: #15803d;
  --success-soft: #f0fdf4;
  --success-border: #bbf7d0;
  --shadow-1: 0 1px 2px rgba(15, 23, 42, 0.06), 0 2px 10px rgba(15, 23, 42, 0.06);
  --shadow-2: 0 2px 4px rgba(15, 23, 42, 0.06), 0 12px 28px rgba(15, 23, 42, 0.1);
  --radius: 12px;
  --gap-small: 20px;
}

@media (prefers-color-scheme: dark) {
  :root {
    --bg: #0b1220;
    --surface: #111a2b;
    --surface-soft: #16203a;
    --text: #e2e8f0;
    --text-muted: #a3b1c6;
    --text-subtle: #7f8ea8;
    --border: #24314a;
    --accent: #8ab2f0;
    --accent-soft: #17243d;
    --accent-border: #2f4a72;
    --danger: #e8a4a4;
    --danger-soft: #2a1719;
    --danger-border: #4a2a2f;
    --success: #9ed3b1;
    --success-soft: #13251b;
    --success-border: #2a4a37;
    --shadow-1: 0 1px 2px rgba(0, 0, 0, 0.45), 0 2px 10px rgba(0, 0, 0, 0.35);
    --shadow-2: 0 2px 4px rgba(0, 0, 0, 0.5), 0 14px 30px rgba(0, 0, 0, 0.45);
  }
}

* {
  box-sizing: border-box;
}

body {
  margin: 0;
  font-family: system-ui, -apple-system, 'Segoe UI', sans-serif;
  font-weight: 400;
  line-height: 1.5;
  background: var(--bg);
  color: var(--text);
}

header {
  background: var(--surface);
  padding: 20px 32px;
  box-shadow: var(--shadow-1);
  position: sticky;
  top: 0;
  z-index: 10;
}

.headline {
  display: flex;
  align-items: baseline;
  gap: var(--gap-small);
}

h1 {
  margin: 0 0 16px;
  font-size: 21px;
  line-height: 1.1;
  letter-spacing: -0.01em;
}

.loading {
  font-size: 13px;
  color: var(--text-subtle);
}

.controls {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--gap-small);
}

.controls label {
  display: flex;
  align-items: baseline;
  gap: 8px;
  font-size: 14px;
  color: var(--text-muted);
}

.controls select {
  padding: 8px 12px;
  border: 1px solid var(--border);
  border-radius: 8px;
  background: var(--surface);
  color: var(--text);
  font: inherit;
}

.lang {
  padding: 8px 18px;
  border: 1px solid var(--accent-border);
  background: var(--accent-soft);
  color: var(--accent);
  border-radius: 8px;
  font: inherit;
  cursor: pointer;
}

main {
  padding: 32px;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 24px;
  max-width: 1400px;
  margin: 0 auto;
}

.banner {
  grid-column: 1 / -1;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--gap-small);
  padding: 14px 20px;
  border: 1px solid var(--danger-border);
  background: var(--danger-soft);
  color: var(--danger);
  border-radius: var(--radius);
  font-size: 14px;
  text-align: left;
}

.retry {
  flex: none;
  padding: 10px 20px;
  border: 1px solid var(--danger-border);
  background: transparent;
  color: var(--danger);
  border-radius: 8px;
  font: inherit;
  cursor: pointer;
}

.panel {
  min-width: 0;
  padding: 24px;
  background: var(--surface);
  border-radius: var(--radius);
  box-shadow: var(--shadow-1);
}

.panel.full {
  grid-column: 1 / -1;
}

.panel h2 {
  margin: 8px 0 16px;
  font-size: 15px;
  font-weight: 600;
  line-height: 1.2;
  color: var(--text-muted);
}

.tools {
  grid-column: 1 / -1;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 24px;
}

.chart-wrap {
  position: relative;
}

.chart-empty {
  position: absolute;
  inset: 0;
  display: grid;
  align-content: center;
  justify-items: center;
  gap: 12px;
  padding: 24px;
  text-align: center;
}

.chart-empty p {
  margin: 0;
  font-size: 14px;
  color: var(--text-subtle);
}

.chart-empty button {
  padding: 10px 22px;
  border: 1px solid var(--accent-border);
  background: var(--accent-soft);
  color: var(--accent);
  border-radius: 8px;
  font: inherit;
  cursor: pointer;
}

@media (prefers-color-scheme: dark) {
  .chart svg {
    filter: saturate(0.82);
  }
}

@media (max-width: 900px) {
  main {
    grid-template-columns: 1fr;
    padding: 20px;
  }

  .tools {
    grid-template-columns: 1fr;
  }

  header {
    padding: 16px 20px;
  }
}
</style>
