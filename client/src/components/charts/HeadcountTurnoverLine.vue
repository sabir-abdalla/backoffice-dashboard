<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import * as d3 from 'd3'
import { useD3Chart } from '../../composables/useD3Chart'
import type { HeadcountPoint } from '../../types'

const props = defineProps<{ data: HeadcountPoint[]; loading?: boolean }>()
const emit = defineEmits<{ reload: [] }>()
const { t } = useI18n()
const el = ref<HTMLElement | null>(null)
const showEmpty = computed(() => props.data.length === 0 && !props.loading)

const HEADCOUNT_COLOR = '#4e79a7'
const TURNOVER_COLOR = '#e15759'

useD3Chart(
  el,
  () => props.data,
  (svg, data, width, height) => {
    if (data.length === 0) return

    const margin = { top: 20, right: 64, bottom: 44, left: 56 }
    const innerWidth = width - margin.left - margin.right
    const innerHeight = height - margin.top - margin.bottom
    const root = svg
      .append('g')
      .attr('transform', `translate(${margin.left},${margin.top})`)

    const x = d3
      .scalePoint<string>()
      .domain(data.map((point) => point.month))
      .range([0, innerWidth])
      .padding(0.5)

    const maxHeadcount = d3.max(data, (point) => point.headcount) ?? 0
    const maxTurnover = d3.max(data, (point) => point.turnover) ?? 0
    const yHeadcount = d3
      .scaleLinear()
      .domain([0, maxHeadcount || 1])
      .nice()
      .range([innerHeight, 0])
    const yTurnover = d3
      .scaleLinear()
      .domain([0, maxTurnover || 1])
      .nice()
      .range([innerHeight, 0])

    const xAxis = d3
      .axisBottom(x)
      .tickValues(x.domain().filter((_, index) => index % 2 === 0))
      .tickFormat((month) => month.slice(2))
    root.append('g').attr('transform', `translate(0,${innerHeight})`).call(xAxis)

    const leftAxis = root.append('g').call(d3.axisLeft(yHeadcount).ticks(5))
    leftAxis.selectAll('text').attr('fill', HEADCOUNT_COLOR)
    leftAxis.selectAll('line, path').attr('stroke', HEADCOUNT_COLOR)

    const rightAxis = root
      .append('g')
      .attr('transform', `translate(${innerWidth},0)`)
      .call(d3.axisRight(yTurnover).ticks(5).tickFormat(d3.format('d')))
    rightAxis.selectAll('text').attr('fill', TURNOVER_COLOR)
    rightAxis.selectAll('line, path').attr('stroke', TURNOVER_COLOR)

    const headcountLine = d3
      .line<HeadcountPoint>()
      .x((point) => x(point.month) ?? 0)
      .y((point) => yHeadcount(point.headcount))
    const turnoverLine = d3
      .line<HeadcountPoint>()
      .x((point) => x(point.month) ?? 0)
      .y((point) => yTurnover(point.turnover))

    root
      .append('path')
      .datum(data)
      .attr('fill', 'none')
      .attr('stroke', HEADCOUNT_COLOR)
      .attr('stroke-width', 2)
      .attr('d', headcountLine)
    root
      .append('path')
      .datum(data)
      .attr('fill', 'none')
      .attr('stroke', TURNOVER_COLOR)
      .attr('stroke-width', 2)
      .attr('d', turnoverLine)

    const legend = root.append('g').attr('transform', 'translate(0,-6)')
    legend
      .append('rect')
      .attr('width', 12)
      .attr('height', 12)
      .attr('rx', 2)
      .attr('fill', HEADCOUNT_COLOR)
    legend
      .append('text')
      .attr('x', 18)
      .attr('y', 10)
      .attr('font-size', 12)
      .attr('fill', 'currentColor')
      .text(t('charts.headcount'))
    legend
      .append('rect')
      .attr('x', 120)
      .attr('width', 12)
      .attr('height', 12)
      .attr('rx', 2)
      .attr('fill', TURNOVER_COLOR)
    legend
      .append('text')
      .attr('x', 138)
      .attr('y', 10)
      .attr('font-size', 12)
      .attr('fill', 'currentColor')
      .text(t('charts.turnover'))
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
