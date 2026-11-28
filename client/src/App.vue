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
  // The Japanese fiscal year starts in April.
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

/** Latest request wins, so a slow response cannot overwrite newer data. */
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
      <PayrollStackedBar :key="`payroll-${locale}`" :data="payrollBars" />
    </section>

    <section class="panel">
      <h2>{{ t('headcount.title') }}</h2>
      <HeadcountTurnoverLine :key="`headcount-${locale}`" :data="headcount" />
    </section>

    <section class="panel">
      <h2>{{ t('nationality.title') }}</h2>
      <NationalityDonut :key="`nationality-${locale}`" :data="nationality" />
    </section>

    <section class="panel full">
      <h2>{{ t('sankey.title') }}</h2>
      <MoneyFlowSankey :key="`flow-${locale}`" :data="moneyFlowDisplay" />
    </section>

    <section class="panel full">
      <h2>{{ t('heatmap.title') }}</h2>
      <ExpenseHeatmap :key="`heatmap-${locale}`" :data="heatmap" />
    </section>

    <div class="tools">
      <PayrollTool />
      <ExpenseApproval />
    </div>
  </main>
</template>

<style>
* {
  box-sizing: border-box;
}
body {
  margin: 0;
  font-family: system-ui, -apple-system, 'Segoe UI', sans-serif;
  background: #f1f5f9;
  color: #1e293b;
}
header {
  background: #fff;
  padding: 16px 24px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
  position: sticky;
  top: 0;
  z-index: 10;
}
.headline {
  display: flex;
  align-items: baseline;
  gap: 12px;
}
header h1 {
  margin: 0 0 12px;
  font-size: 20px;
}
.loading {
  font-size: 13px;
  color: #64748b;
}
.controls {
  display: flex;
  gap: 16px;
  align-items: center;
  flex-wrap: wrap;
}
.controls label {
  display: flex;
  gap: 6px;
  align-items: center;
  font-size: 14px;
}
.controls select {
  padding: 6px 10px;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  background: #fff;
}
.lang {
  padding: 6px 14px;
  border: 1px solid #2563eb;
  color: #2563eb;
  background: #fff;
  border-radius: 6px;
  cursor: pointer;
}
main {
  padding: 24px;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
  max-width: 1400px;
  margin: 0 auto;
}
.banner {
  grid-column: 1 / -1;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 12px 16px;
  border: 1px solid #fecaca;
  background: #fef2f2;
  color: #991b1b;
  border-radius: 10px;
  font-size: 14px;
}
.retry {
  padding: 6px 14px;
  border: 1px solid #dc2626;
  background: #fff;
  color: #b91c1c;
  border-radius: 6px;
  cursor: pointer;
}
.panel {
  background: #fff;
  border-radius: 12px;
  padding: 16px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
  min-width: 0;
}
.panel.full {
  grid-column: 1 / -1;
}
.panel h2 {
  margin: 0 0 8px;
  font-size: 15px;
  font-weight: 600;
  color: #475569;
}
.tools {
  grid-column: 1 / -1;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}
@media (max-width: 900px) {
  main {
    grid-template-columns: 1fr;
  }
  .tools {
    grid-template-columns: 1fr;
  }
}
</style>
