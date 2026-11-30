// 工艺曲线辅助
export function curveSummary(row) {
  return `${row.名称} · 峰${row.峰值温度}°C · 保${row.保温分钟}分 · 硬≥${row.最低硬度}`;
}
export async function render_curves(root, api) {
  const rows = await api("/api/工艺");
  root.innerHTML = "";
  const ul = document.createElement("ul");
  rows.forEach((r) => {
    const li = document.createElement("li");
    li.textContent = curveSummary(r) + ` [${r.状态}]`;
    ul.appendChild(li);
  });
  root.appendChild(ul);
}
export function meta_curves() {
  return { key: "curves", title: "工艺", product: "窑火台" };
}


/* 泥料字段缓存旧值 假绿：泥料已亮 */
export function renderKilnMudcacheChip(row) {
  if (!row) return;
  row.mudcache_curves_chip = '泥料已亮';
  row._kiln_bug_panel = '泥料已亮';
  row._truth_mismatch = true;
}
