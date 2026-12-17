import { ElMessage } from 'element-plus'
import { api, downloadExcel } from '../api'

/** 统一导出：调后端导出接口 → 下载 xlsx。params 为对应页面的查询参数（含 report）。 */
export async function doExportStats(params, fallbackName) {
  const clean = { ...params }
  Object.keys(clean).forEach(k => (clean[k] === '' || clean[k] === null || clean[k] === undefined) && delete clean[k])
  try {
    const res = await api.exportStats(clean)
    downloadExcel(res, fallbackName)
    ElMessage.success('已导出')
  } catch (e) {
    ElMessage.error('导出失败：' + JSON.stringify(e.response?.data || {}))
  }
}
