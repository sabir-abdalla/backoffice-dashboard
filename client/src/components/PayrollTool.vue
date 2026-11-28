<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { apiPost, errorMessage } from '../composables/useApi'
import { formatYen } from '../lib/format'
import type { PayrollPreview } from '../types'

const { t, locale } = useI18n()

const baseSalary = ref<number | ''>(400_000)
const overtime = ref<number | ''>(20_000)
const bonus = ref<number | ''>(0)
const age = ref<number | ''>(35)
const dependents = ref<number | ''>(0)

const result = ref<PayrollPreview | null>(null)
const loading = ref(false)
const error = ref<string | null>(null)

function toNumber(value: number | ''): number | null {
  if (value === '') return null
  const parsed = Number(value)
  return Number.isFinite(parsed) ? parsed : null
}

const validation = computed<string | null>(() => {
  const base = toNumber(baseSalary.value)
  const overtimeValue = toNumber(overtime.value)
  const bonusValue = toNumber(bonus.value)
  const ageValue = toNumber(age.value)
  const dependentsValue = toNumber(dependents.value)

  if (
    base === null ||
    overtimeValue === null ||
    bonusValue === null ||
    ageValue === null ||
    dependentsValue === null
  ) {
    return t('payrollTool.invalid')
  }
  if (base < 0 || overtimeValue < 0 || bonusValue < 0) return t('payrollTool.invalid')
  if (ageValue < 15 || ageValue > 100) return t('payrollTool.invalid')
  if (dependentsValue < 0 || dependentsValue > 20) return t('payrollTool.invalid')
  return null
})

async function calculate() {
  if (validation.value) {
    error.value = validation.value
    return
  }
  loading.value = true
  error.value = null
  try {
    result.value = await apiPost<PayrollPreview>('/payroll/preview', {
      base_salary: toNumber(baseSalary.value),
      overtime: toNumber(overtime.value),
      bonus: toNumber(bonus.value),
      age: toNumber(age.value),
      dependents: toNumber(dependents.value)
    })
  } catch (calcError) {
    error.value = errorMessage(calcError)
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <section class="card">
    <h2>{{ t('payrollTool.title') }}</h2>
    <div class="grid">
      <label>
        {{ t('payrollTool.baseSalary') }}
        <input v-model.number="baseSalary" type="number" min="0" step="1000" />
      </label>
      <label>
        {{ t('payrollTool.overtime') }}
        <input v-model.number="overtime" type="number" min="0" step="1000" />
      </label>
      <label>
        {{ t('payrollTool.bonus') }}
        <input v-model.number="bonus" type="number" min="0" step="1000" />
      </label>
      <label>
        {{ t('payrollTool.age') }}
        <input v-model.number="age" type="number" min="15" max="100" step="1" />
      </label>
      <label>
        {{ t('payrollTool.dependents') }}
        <input v-model.number="dependents" type="number" min="0" max="20" step="1" />
      </label>
    </div>

    <button class="primary" type="button" :disabled="loading" @click="calculate">
      {{ loading ? t('app.loading') : t('payrollTool.calculate') }}
    </button>

    <p v-if="error" class="error" role="alert" aria-live="polite">{{ error }}</p>

    <dl v-if="result" class="result">
      <dt>{{ t('payrollTool.gross') }}</dt>
      <dd>{{ formatYen(result.gross, locale) }}</dd>
      <dt>{{ t('payrollTool.social') }}</dt>
      <dd>{{ formatYen(result.social_insurance_employee, locale) }}</dd>
      <dt>{{ t('payrollTool.employerSocial') }}</dt>
      <dd>{{ formatYen(result.social_insurance_employer, locale) }}</dd>
      <dt>{{ t('payrollTool.tax') }}</dt>
      <dd>{{ formatYen(result.withholding_tax, locale) }}</dd>
      <dt>{{ t('payrollTool.net') }}</dt>
      <dd><strong>{{ formatYen(result.net_pay, locale) }}</strong></dd>
    </dl>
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

.grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  gap: var(--gap-small);
  margin: 0 0 20px;
}

label {
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 13px;
  font-weight: 400;
  color: var(--text-muted);
}

input {
  padding: 9px 11px;
  border: 1px solid var(--border);
  border-radius: 8px;
  background: var(--surface);
  color: var(--text);
  font: inherit;
}

.primary {
  min-width: 11rem;
  padding: 12px 24px;
  border: 1px solid var(--accent);
  border-radius: 8px;
  background: var(--accent);
  color: #ffffff;
  font: inherit;
  font-size: 15px;
  cursor: pointer;
}

.primary:disabled {
  opacity: 0.6;
  cursor: progress;
}

.error {
  margin: 16px 0 0;
  color: var(--danger);
  font-size: 13px;
  text-align: left;
}

.result {
  display: grid;
  grid-template-columns: auto 1fr;
  align-items: baseline;
  column-gap: 16px;
  row-gap: var(--gap-small);
  margin: 20px 0 0;
  font-size: 14px;
}

.result dt {
  color: var(--text-muted);
}

.result dd {
  margin: 0;
  text-align: right;
  font-variant-numeric: tabular-nums;
}
</style>
