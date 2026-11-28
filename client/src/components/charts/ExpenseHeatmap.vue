<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import * as d3 from 'd3'
import { useD3Chart } from '../../composables/useD3Chart'
import type { HeatmapCell } from '../../types'

const props = defineProps<{ data: HeatmapCell[]; loading?: boolean }>()
const emit = defineEmits<{ reload: [] }>()
const { t } = useI18n()
const el = ref<HTMLElement | null>(null)
const showEmpty = computed(() => props.data.length === 0 && !props.loading)

const CELL = 14
const WEEKDAYS = ['S', 'M', 'T', 'W', 'T', 'F', 'S']

interface DatedCell {
  date: Date
  count: number
}

useD3Chart(
  el,
  () => props.data,
  (svg, data, width, height) => {
    if (data.length === 0) return

    const parse = d3.timeParse('%Y-%m-%d')
    const cells: DatedCell[] = []
    for (const cell of data) {
      const date = parse(cell.date)
      if (date) cells.push({ date, count: cell.count })
    }
    if (cells.length === 0) return

    const start = d3.min(cells, (cell) => cell.date) ?? new Date()
    const end = d3.max(cells, (cell) => cell.date) ?? new Date()
    const firstSunday = d3.timeWeek.floor(start)
    const maxCount = d3.max(cells, (cell) => cell.count) ?? 1
    const counts = new Map(
      cells.map((cell) => [d3.timeFormat('%Y-%m-%d')(cell.date), cell.count])
    )
    const color = d3
      .scaleSequential(d3.interpolateGreens)
      .domain([0, maxCount || 1])

    const margin = { top: 26, left: 34 }
    const root = svg
      .append('g')
      .attr('transform', `translate(${margin.left},${margin.top})`)

    const x = (date: Date): number => d3.timeWeek.count(firstSunday, date)
    const y = (date: Date): number => date.getDay()

    const days = d3.timeDays(firstSunday, d3.timeDay.offset(end, 1))
    root
      .selectAll<SVGRectElement, Date>('rect')
      .data(days)
      .join('rect')
      .attr('x', (day) => x(day) * CELL)
      .attr('y', (day) => y(day) * CELL)
      .attr('width', CELL - 2)
      .attr('height', CELL - 2)
      .attr('rx', 2)
      .attr('fill', (day) => {
        const key = d3.timeFormat('%Y-%m-%d')(day)
        return color(counts.get(key) ?? 0)
      })
      .append('title')
      .text((day) => {
        const key = d3.timeFormat('%Y-%m-%d')(day)
        return `${key}: ${counts.get(key) ?? 0}`
      })

    root
      .append('g')
      .selectAll<SVGTextElement, string>('text')
      .data(WEEKDAYS)
      .join('text')
      .attr('x', -10)
      .attr('y', (_, index) => index * CELL + CELL * 0.7)
      .attr('text-anchor', 'end')
      .attr('font-size', 10)
      .attr('fill', 'currentColor')
      .attr('opacity', 0.8)
      .text((day) => day)

    const months = d3.timeMonths(d3.timeMonth.floor(start), d3.timeDay.offset(end, 1))
    root
      .append('g')
      .selectAll<SVGTextElement, Date>('text')
      .data(months)
      .join('text')
      .attr('x', (month) => x(month) * CELL)
      .attr('y', -8)
      .attr('font-size', 10)
      .attr('fill', 'currentColor')
      .attr('opacity', 0.8)
      .text((month) => d3.timeFormat('%b')(month))
  },
  180
)
</script>

<template>
  <div class="chart-wrap">
    <div ref="el" class="chart" />
    <div v-if="showEmpty" class="chart-empty">
      <p>{{ t('charts.noData') }}</p>
      <button type="button" @click="emit('reload')">{{ t('app.reload') }}</button>
    </div>
  </div>
</template>

<style scoped>
.chart {
  width: 100%;
  min-height: 160px;
  color: var(--text-muted);
}
</style>
