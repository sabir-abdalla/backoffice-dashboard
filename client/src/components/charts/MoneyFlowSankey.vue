<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import * as d3 from 'd3'
import { sankey, sankeyLinkHorizontal, type SankeyGraph } from 'd3-sankey'
import { useD3Chart } from '../../composables/useD3Chart'
import { drawEmptyState } from '../../lib/chart'
import { formatCompactYen } from '../../lib/format'
import type { MoneyFlow } from '../../types'

const props = defineProps<{ data: MoneyFlow }>()
const { t, locale } = useI18n()
const el = ref<HTMLElement | null>(null)

useD3Chart(
  el,
  () => props.data,
  (svg, data, width, height) => {
    if (data.links.length === 0) {
      drawEmptyState(svg, width, height, t('charts.noData'))
      return
    }

    const margin = 24
    const graph: SankeyGraph<any, any> = {
      nodes: data.nodes.map((node) => ({ ...node })),
      links: data.links.map((link) => ({ ...link }))
    }

    const generator = sankey<any, any>()
      .nodeWidth(20)
      .nodePadding(18)
      .extent([
        [margin, margin],
        [width - margin, height - margin]
      ])

    const { nodes, links } = generator(graph)
    const color = d3.scaleOrdinal<string, string>(d3.schemeCategory10)

    svg
      .append('g')
      .selectAll<SVGPathElement, any>('path')
      .data(links)
      .join('path')
      .attr('d', sankeyLinkHorizontal())
      .attr('fill', 'none')
      .attr('stroke', (link: any) => color(link.source.key))
      .attr('stroke-width', (link: any) => Math.max(1, link.width ?? 0))
      .attr('opacity', 0.45)
      .append('title')
      .text(
        (link: any) =>
          `${link.source.name} → ${link.target.name}: ${formatCompactYen(
            link.value,
            locale.value
          )}`
      )

    const nodeGroup = svg.append('g')
    nodeGroup
      .selectAll<SVGRectElement, any>('rect')
      .data(nodes)
      .join('rect')
      .attr('x', (node: any) => node.x0)
      .attr('y', (node: any) => node.y0)
      .attr('height', (node: any) => Math.max(2, node.y1 - node.y0))
      .attr('width', (node: any) => node.x1 - node.x0)
      .attr('rx', 3)
      .attr('fill', (node: any) => color(node.key))

    svg
      .append('g')
      .selectAll<SVGTextElement, any>('text')
      .data(nodes)
      .join('text')
      .attr('x', (node: any) => (node.x0 < width / 2 ? node.x1 + 8 : node.x0 - 8))
      .attr('y', (node: any) => (node.y0 + node.y1) / 2)
      .attr('text-anchor', (node: any) =>
        node.x0 < width / 2 ? 'start' : 'end'
      )
      .attr('dominant-baseline', 'middle')
      .attr('font-size', 12)
      .attr('fill', '#334155')
      .text((node: any) => node.name)
  }
)
</script>

<template>
  <div ref="el" class="chart" />
</template>

<style scoped>
.chart {
  width: 100%;
  min-height: 450px;
}
</style>
