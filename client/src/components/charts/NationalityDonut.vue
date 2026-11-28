<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import * as d3 from 'd3'
import { useD3Chart } from '../../composables/useD3Chart'
import { drawEmptyState } from '../../lib/chart'
import type { NationalitySlice } from '../../types'

const props = defineProps<{ data: NationalitySlice[] }>()
const { t } = useI18n()
const el = ref<HTMLElement | null>(null)

useD3Chart(
  el,
  () => props.data,
  (svg, data, width, height) => {
    if (data.length === 0) {
      drawEmptyState(svg, width, height, t('charts.noData'))
      return
    }

    const radius = Math.min(width, height) / 2 - 24
    const root = svg
      .append('g')
      .attr('transform', `translate(${(width - radius) / 2},${height / 2})`)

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
      .attr('stroke', '#fff')
      .attr('stroke-width', 2)

    const total = d3.sum(data, (slice) => slice.value)
    root
      .append('text')
      .attr('text-anchor', 'middle')
      .attr('dy', '-0.2em')
      .attr('font-size', 22)
      .attr('font-weight', 600)
      .attr('fill', '#1e293b')
      .text(String(total))
    root
      .append('text')
      .attr('text-anchor', 'middle')
      .attr('dy', '1.2em')
      .attr('font-size', 12)
      .attr('fill', '#64748b')
      .text(t('nationality.title'))

    const legend = svg.append('g').attr('transform', 'translate(12,16)')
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
        .attr('fill', '#475569')
        .text(`${slice.label} (${slice.value})`)
    })
  }
)
</script>

<template>
  <div ref="el" class="chart" />
</template>

<style scoped>
.chart {
  width: 100%;
  min-height: 400px;
}
</style>
