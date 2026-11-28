import { onBeforeUnmount, onMounted, watch, type Ref } from 'vue'
import * as d3 from 'd3'

export type ChartSvg = d3.Selection<SVGSVGElement, unknown, null, undefined>

export type DrawFn<T> = (
  svg: ChartSvg,
  data: T,
  width: number,
  height: number
) => void

const MIN_WIDTH = 320

/**
 * Mounts a responsive D3 chart inside `container`.
 *
 * The viewBox is refreshed on every render and a ResizeObserver redraws on
 * container resizes, so the chart never keeps a stale coordinate system.
 */
export function useD3Chart<T>(
  container: Ref<HTMLElement | null>,
  getData: () => T,
  draw: DrawFn<T>,
  height = 400
): { render: () => void } {
  let svg: ChartSvg | null = null
  let observer: ResizeObserver | null = null
  let frame = 0

  const render = () => {
    const element = container.value
    if (!element) return

    const width = Math.max(element.clientWidth || 0, MIN_WIDTH)

    if (!svg || svg.node()?.parentNode !== element) {
      svg?.remove()
      svg = d3
        .select(element)
        .append('svg')
        .attr('width', '100%')
        .attr('height', height)
        .attr('role', 'img')
    }

    svg.attr('viewBox', `0 0 ${width} ${height}`)
    svg.selectAll('*').remove()
    draw(svg, getData(), width, height)
  }

  const scheduleRender = () => {
    window.cancelAnimationFrame(frame)
    frame = window.requestAnimationFrame(render)
  }

  onMounted(() => {
    render()
    if (container.value && typeof ResizeObserver !== 'undefined') {
      observer = new ResizeObserver(scheduleRender)
      observer.observe(container.value)
    }
  })

  watch(getData, render, { deep: true })

  onBeforeUnmount(() => {
    observer?.disconnect()
    observer = null
    window.cancelAnimationFrame(frame)
    svg?.remove()
    svg = null
  })

  return { render }
}
