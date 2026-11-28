export interface Department {
  id: number
  name_en: string
  name_ja: string
}

export interface PayrollRow {
  department_id: number
  name_en: string
  name_ja: string
  base: number
  overtime: number
  bonus: number
  social: number
}

/** Payroll row with the department name already localised for the chart. */
export interface PayrollBar {
  department: string
  base: number
  overtime: number
  bonus: number
  social: number
}

export interface HeadcountPoint {
  month: string
  headcount: number
  turnover: number
}

export interface NationalitySlice {
  label: string
  value: number
}

export type SankeyNodeKey =
  | 'client'
  | 'payroll'
  | 'expenses'
  | 'tax'
  | 'social'
  | 'net'
  | 'operating'

export interface SankeyNode {
  key: SankeyNodeKey | string
  name: string
}

export interface SankeyLink {
  source: number
  target: number
  value: number
}

export interface MoneyFlow {
  nodes: SankeyNode[]
  links: SankeyLink[]
}

export interface HeatmapCell {
  date: string
  count: number
}

export type ExpenseStatus = 'pending' | 'approved' | 'rejected'

export interface Expense {
  id: number
  employee_id: number
  amount: number
  category: string
  description: string | null
  submitted_date: string
  status: ExpenseStatus
}

export interface PayrollPreview {
  gross: number
  social_insurance_employee: number
  social_insurance_employer: number
  withholding_tax: number
  net_pay: number
}
