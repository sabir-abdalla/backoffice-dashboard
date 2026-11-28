import type * as d3 from 'd3'

/** Centred placeholder text for charts that have no data to draw. */
export function drawEmptyState(
  svg: d3.Selection<SVGSVGElement, unknown, null, undefined>,
  width: number,
  height: number,
  message: string
): void {
  svg
    .append('text')
    .attr('x', width / 2)
    .attr('y', height / 2)
    .attr('text-anchor', 'middle')
    .attr('fill', '#94a3b8')
    .attr('font-size', 14)
    .text(message)
}
