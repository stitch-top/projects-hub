import { nextTick } from 'vue'

/**
 * 按容器可用高度自适应表格行高：内容放得下时保持默认行高（各页一致），
 * 仅当内容超出时等比压缩单元格 padding，让所有行可见、无内部滚动条。
 * 先还原默认 padding 再测量，算法幂等，可安全重复调用。
 *
 * @param {import('vue').Ref|Function} containerRef 包裹表格的容器 ref（.flat-groups），或返回该 ref 的函数（用于多 tab 按当前项选择）
 * @param {number} [gap=2] 底部预留像素，避免临界值触发滚动条
 */
export async function fitRows(containerRef, gap = 2) {
  await nextTick()
  const refObj = typeof containerRef === 'function' ? containerRef() : containerRef
  const root = refObj?.value
  if (!root || !root.clientHeight) return
  const rows = root.querySelectorAll('.el-table__body tbody tr')
  const cells = root.querySelectorAll('.el-table__body td.el-table__cell')
  const ths = root.querySelectorAll('.el-table__header th.el-table__cell')
  if (!rows.length || !cells.length) return
  // 先还原默认行高，避免上一次撑大的内联 padding 影响本次测量
  cells.forEach(c => { c.style.padding = '' })
  ths.forEach(c => { c.style.padding = '' })
  await nextTick()
  const avail = root.clientHeight
  const rr = root.getBoundingClientRect()
  const lastBottom = rows[rows.length - 1].getBoundingClientRect().bottom
  const contentH = lastBottom - rr.top
  const delta = avail - contentH - gap
  // 放得下就保持默认行高，各页行高一致；行少时不再撑大，避免记录忽高忽低
  if (delta >= 0) return
  // 仅当内容超出时压缩 padding，让所有行尽量可见、无内部滚动条
  const basePad = parseFloat(getComputedStyle(cells[0]).paddingTop) || 8
  const add = delta / (rows.length * 2) // 缩减量分给每行的上下两侧
  const cellPad = Math.max(1, basePad + add)
  cells.forEach(c => { c.style.padding = cellPad + 'px 0' })
  if (ths.length) {
    const baseTh = parseFloat(getComputedStyle(ths[0]).paddingTop) || 8
    const thPad = Math.max(1, baseTh + add)
    ths.forEach(c => { c.style.padding = thPad + 'px 0' })
  }
}

/**
 * 监听窗口尺寸变化并在卸载时清理，供页面复用。
 * @param {Function} fitFn 执行铺满的函数（可返回 Promise）
 */
export function watchFitRows(fitFn) {
  const onResize = () => fitFn()
  window.addEventListener('resize', onResize)
  return () => window.removeEventListener('resize', onResize)
}
