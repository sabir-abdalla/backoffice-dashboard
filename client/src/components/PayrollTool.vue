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
    <button type="button" :disabled="loading" @click="calculate">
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
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  gap: 12px;
  margin: 12px 0;
}
label {
  display: flex;
  flex-direction: column;
  font-size: 13px;
  gap: 4px;
}
input {
  padding: 6px 8px;
  border: 1px solid #ccc;
  border-radius: 6px;
}
button {
  padding: 8px 18px;
  background: #2563eb;
  color: #fff;
  border: 0;
  border-radius: 6px;
  cursor: pointer;
}
button:disabled {
  opacity: 0.6;
  cursor: progress;
}
.error {
  margin: 12px 0 0;
  color: #b91c1c;
  font-size: 13px;
}
.result {
  display: grid;
  grid-template-columns: auto 1fr;
  gap: 6px 16px;
  margin-top: 16px;
  font-size: 14px;
}
.result dt {
  color: #64748b;
}
.result dd {
  margin: 0;
  text-align: right;
  font-variant-numeric: tabular-nums;
}
</style>
