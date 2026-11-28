<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import * as d3 from 'd3'
import { useD3Chart } from '../../composables/useD3Chart'
import type { NationalitySlice } from '../../types'

const props = defineProps<{ data: NationalitySlice[]; loading?: boolean }>()
const emit = defineEmits<{ reload: [] }>()
const { t } = useI18n()
const el = ref<HTMLElement | null>(null)
const showEmpty = computed(() => props.data.length === 0 && !props.loading)

useD3Chart(
  el,
  () => props.data,
  (svg, data, width, height) => {
    if (data.length === 0) return

    const legendWidth = Math.min(170, Math.max(118, width * 0.26))
    const plotWidth = width - legendWidth
    const radius = Math.max(56, Math.min(plotWidth / 2, height / 2) - 18)
    const root = svg
      .append('g')
      .attr('transform', `translate(${legendWidth + plotWidth / 2},${height / 2})`)

    const color = d3.scaleOrdinal<string, string>().range(d3.schemeTableau10)
    const arcs = d3
      .pie<NationalitySlice>()
      .value((slice) => slice.value)
      .sort(null)(data)
    const arc = d3
      .arc<d3.PieArcDatum<NationalitySlice>>()
      .innerRadius(radius * 0.55)
      .outerRadius(radius)

    root
      .selectAll<SVGPathElement, d3.PieArcDatum<NationalitySlice>>('path')
      .data(arcs)
      .join('path')
      .attr('d', arc)
      .attr('fill', (slice) => color(slice.data.label))
      .attr('stroke', 'var(--surface)')
      .attr('stroke-width', 2)

    const total = d3.sum(data, (slice) => slice.value)
    root
      .append('text')
      .attr('text-anchor', 'middle')
      .attr('dy', '-0.2em')
      .attr('font-size', 22)
      .attr('font-weight', 600)
      .attr('fill', 'var(--text)')
      .text(String(total))
    root
      .append('text')
      .attr('text-anchor', 'middle')
      .attr('dy', '1.2em')
      .attr('font-size', 12)
      .attr('fill', 'currentColor')
      .text(t('nationality.title'))

    const legend = svg.append('g').attr('transform', 'translate(8,20)')
    data.forEach((slice, index) => {
      const item = legend
        .append('g')
        .attr('transform', `translate(0,${index * 22})`)
      item
        .append('rect')
        .attr('width', 12)
        .attr('height', 12)
        .attr('rx', 2)
        .attr('fill', color(slice.label))
      item
        .append('text')
        .attr('x', 18)
        .attr('y', 10)
        .attr('font-size', 12)
        .attr('fill', 'currentColor')
        .text(`${slice.label} (${slice.value})`)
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
