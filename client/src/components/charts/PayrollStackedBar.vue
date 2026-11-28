<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import * as d3 from 'd3'
import { useD3Chart } from '../../composables/useD3Chart'
import { formatCompactYen } from '../../lib/format'
import type { PayrollBar } from '../../types'

const props = defineProps<{ data: PayrollBar[]; loading?: boolean }>()
const emit = defineEmits<{ reload: [] }>()
const { t, locale } = useI18n()
const el = ref<HTMLElement | null>(null)
const showEmpty = computed(() => props.data.length === 0 && !props.loading)

const KEYS = ['base', 'overtime', 'bonus', 'social'] as const
type StackKey = (typeof KEYS)[number]

const colors = d3
  .scaleOrdinal<StackKey, string>()
  .domain([...KEYS])
  .range(['#4e79a7', '#f28e2b', '#59a14f', '#b07aa1'])

useD3Chart(
  el,
  () => props.data,
  (svg, data, width, height) => {
    if (data.length === 0) return

    const margin = { top: 20, right: 20, bottom: 64, left: 84 }
    const innerWidth = width - margin.left - margin.right
    const innerHeight = height - margin.top - margin.bottom
    const root = svg
      .append('g')
      .attr('transform', `translate(${margin.left},${margin.top})`)

    const stacked = d3.stack<PayrollBar, StackKey>().keys([...KEYS])(data)
    const x = d3
      .scaleBand<string>()
      .domain(data.map((row) => row.department))
      .range([0, innerWidth])
      .padding(0.2)
    const maximum =
      d3.max(stacked, (series) => d3.max(series, (point) => point[1]) ?? 0) ?? 0
    const y = d3
      .scaleLinear()
      .domain([0, maximum || 1])
      .nice()
      .range([innerHeight, 0])

    root
      .append('g')
      .attr('transform', `translate(0,${innerHeight})`)
      .call(d3.axisBottom(x))
    root
      .append('g')
      .call(
        d3
          .axisLeft(y)
          .ticks(6)
          .tickFormat((value) => formatCompactYen(Number(value), locale.value))
      )

    root
      .selectAll<SVGGElement, d3.Series<PayrollBar, StackKey>>('g.series')
      .data(stacked)
      .join('g')
      .attr('class', 'series')
      .attr('fill', (series) => colors(series.key))
      .selectAll<SVGRectElement, d3.SeriesPoint<PayrollBar>>('rect')
      .data((series) => series)
      .join('rect')
      .attr('x', (point) => x(point.data.department) ?? 0)
      .attr('y', (point) => y(point[1]))
      .attr('height', (point) => Math.max(0, y(point[0]) - y(point[1])))
      .attr('width', x.bandwidth())

    const legend = root
      .append('g')
      .attr('transform', `translate(0,${innerHeight + 34})`)
    KEYS.forEach((key, index) => {
      const item = legend
        .append('g')
        .attr('transform', `translate(${index * 130},0)`)
      item
        .append('rect')
        .attr('width', 12)
        .attr('height', 12)
        .attr('rx', 2)
        .attr('fill', colors(key))
      item
        .append('text')
        .attr('x', 18)
        .attr('y', 10)
        .attr('font-size', 12)
        .attr('fill', 'currentColor')
        .text(t(`payroll.${key}`))
    })
  }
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
  min-height: 400px;
  color: var(--text-muted);
}
</style>
