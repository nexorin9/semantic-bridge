/**
 * 语义桥接平台 - Web 前端交互逻辑
 * 实现术语映射、字典搜索、Tab切换、统计图表等功能
 */

// API 基础路径（假设 API 服务器运行在同端口）
const API_BASE = '';

// 全局状态
let currentTab = 'tab-icd10';
let currentSystem = 'icd10';

// 字典 Tab 与系统名的映射
const TAB_SYSTEM_MAP = {
  'tab-icd10': 'icd10',
  'tab-medical': 'medical_insurance',
  'tab-lis': 'lis',
  'tab-custom': 'hospital_custom'
};

// 系统名与中文显示映射
const SYSTEM_NAMES = {
  'icd10': 'ICD-10',
  'medical_insurance': '医保编码',
  'lis': 'LIS检验码',
  'hospital_custom': '院内自定义',
  'nhc_standard': '卫健委标准',
  'his_billing': 'HIS计费',
  'hospital_drug': '院内药品'
};

/**
 * 初始化页面
 */
function init() {
  // 绑定表单提交事件
  const mappingForm = document.getElementById('mappingForm');
  if (mappingForm) {
    mappingForm.addEventListener('submit', handleMappingSubmit);
  }

  // 绑定 Tab 点击事件
  const tabs = document.querySelectorAll('.tab');
  tabs.forEach(tab => {
    tab.addEventListener('click', handleTabClick);
  });

  // 绑定字典搜索按钮
  const dictSearchBtn = document.getElementById('dictSearchBtn');
  if (dictSearchBtn) {
    dictSearchBtn.addEventListener('click', handleDictSearch);
  }

  // 绑定 Enter 键搜索
  const dictSearchInput = document.getElementById('dictSearchInput');
  if (dictSearchInput) {
    dictSearchInput.addEventListener('keypress', (e) => {
      if (e.key === 'Enter') {
        handleDictSearch();
      }
    });
  }

  // 加载初始数据
  loadStats();
  loadDictList(currentSystem);
}

/**
 * 处理术语映射表单提交
 */
async function handleMappingSubmit(e) {
  e.preventDefault();

  const termInput = document.getElementById('termInput');
  const sourceSelect = document.getElementById('sourceSelect');
  const targetSelect = document.getElementById('targetSelect');
  const mapBtn = document.getElementById('mapBtn');
  const resultsArea = document.getElementById('resultsArea');

  const term = termInput.value.trim();
  const source = sourceSelect.value;
  const target = targetSelect.value;

  if (!term) {
    return;
  }

  // 显示加载状态
  mapBtn.disabled = true;
  resultsArea.innerHTML = `
    <div class="loading-overlay">
      <div class="spinner"></div>
      <span>正在映射...</span>
    </div>
  `;

  try {
    const result = await mapTerm(term, source, target);
    renderResults(result, resultsArea);
  } catch (error) {
    resultsArea.innerHTML = `
      <div class="error-msg">
        映射失败: ${error.message}
      </div>
    `;
  } finally {
    mapBtn.disabled = false;
  }
}

/**
 * 调用术语映射 API
 */
async function mapTerm(term, source, target) {
  const response = await fetch(`${API_BASE}/api/map`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({ term, source, target })
  });

  if (!response.ok) {
    throw new Error(`HTTP ${response.status}: ${response.statusText}`);
  }

  const data = await response.json();

  if (!data.success) {
    throw new Error(data.error || '映射请求失败');
  }

  return data.data;
}

/**
 * 渲染映射结果
 */
function renderResults(result, container) {
  if (!result || (!result.mapped_term && !result.confidence)) {
    container.innerHTML = `
      <div class="no-results">
        <div class="icon">🔍</div>
        <p>未找到匹配结果</p>
      </div>
    `;
    return;
  }

  const confidence = result.confidence || 0;
  const confidenceClass = confidence >= 0.8 ? 'high' : confidence >= 0.5 ? 'medium' : 'low';
  const confidencePercent = Math.round(confidence * 100);
  const ruleType = result.rule_type || 'unknown';
  const mappingPath = result.mapping_path || [];

  // 构建映射路径显示
  let pathHtml = '';
  if (mappingPath.length > 0) {
    pathHtml = mappingPath.map(p => `<span class="mapping-type">${p}</span>`).join(' → ');
  }

  container.innerHTML = `
    <div class="result-card">
      <div class="mapping-path">
        <span class="source-term">${escapeHtml(result.source || '')}</span>
        <span class="arrow">→</span>
        <span class="target-term">${escapeHtml(result.mapped_term || result.target || '')}</span>
      </div>
      <div class="meta">
        <span class="confidence ${confidenceClass}">
          置信度: ${confidencePercent}%
        </span>
        <span class="mapping-type">${escapeHtml(ruleType)}</span>
        ${pathHtml ? `<span>路径: ${pathHtml}</span>` : ''}
      </div>
    </div>
  `;
}

/**
 * 处理 Tab 点击
 */
function handleTabClick(e) {
  const tabId = e.target.dataset.tab;
  if (!tabId) return;

  switchTab(tabId);

  // 加载对应字典列表
  const system = TAB_SYSTEM_MAP[tabId];
  if (system) {
    currentSystem = system;
    loadDictList(system);
  }
}

/**
 * 切换 Tab
 */
function switchTab(tabId) {
  // 更新 Tab 状态
  const tabs = document.querySelectorAll('.tab');
  tabs.forEach(tab => {
    tab.classList.toggle('active', tab.dataset.tab === tabId);
  });

  // 更新内容显示
  const tabContents = document.querySelectorAll('.tab-content');
  tabContents.forEach(content => {
    content.classList.toggle('active', content.id === tabId);
  });

  currentTab = tabId;
}

/**
 * 处理字典搜索
 */
async function handleDictSearch() {
  const searchInput = document.getElementById('dictSearchInput');
  const query = searchInput.value.trim();

  if (!query) {
    // 如果没有搜索词，重新加载当前 Tab 的字典列表
    loadDictList(currentSystem);
    return;
  }

  // 显示加载状态
  const dictList = document.getElementById(`dictList-${currentTab.split('-')[1]}`);
  if (dictList) {
    dictList.innerHTML = `
      <div class="loading-overlay">
        <div class="spinner"></div>
        <span>搜索中...</span>
      </div>
    `;
  }

  try {
    const results = await searchDict(query);
    renderDictSearchResults(results);
  } catch (error) {
    if (dictList) {
      dictList.innerHTML = `
        <div class="error-msg">
          搜索失败: ${error.message}
        </div>
      `;
    }
  }
}

/**
 * 调用字典搜索 API
 */
async function searchDict(query) {
  const response = await fetch(`${API_BASE}/api/dict/search?query=${encodeURIComponent(query)}`);

  if (!response.ok) {
    throw new Error(`HTTP ${response.status}: ${response.statusText}`);
  }

  const data = await response.json();

  if (!data.success) {
    throw new Error(data.error || '搜索请求失败');
  }

  return data.data;
}

/**
 * 渲染字典搜索结果
 */
function renderDictSearchResults(results) {
  const dictList = document.getElementById(`dictList-${currentTab.split('-')[1]}`);
  if (!dictList) return;

  if (!results || results.length === 0) {
    dictList.innerHTML = `
      <div class="no-results">
        <div class="icon">📭</div>
        <p>未找到匹配的术语</p>
      </div>
    `;
    return;
  }

  const html = results.map(item => `
    <div class="dict-item">
      <span class="code">${escapeHtml(item.code || item.name || '')}</span>
      <span class="name">${escapeHtml(item.name || '')}</span>
      <span class="aliases">${escapeHtml((item.aliases || []).join(', '))}</span>
    </div>
  `).join('');

  dictList.innerHTML = html;
}

/**
 * 加载字典列表
 */
async function loadDictList(system) {
  const tabSuffix = {
    'icd10': 'icd10',
    'medical_insurance': 'medical',
    'lis': 'lis',
    'hospital_custom': 'custom'
  }[system] || system;

  const dictList = document.getElementById(`dictList-${tabSuffix}`);
  if (!dictList) return;

  // 显示加载状态
  dictList.innerHTML = `
    <div class="loading-overlay">
      <div class="spinner"></div>
      <span>加载中...</span>
    </div>
  `;

  try {
    // 搜索空字符串以获取所有条目
    const results = await searchDict('');
    // 过滤出当前系统的条目
    const filtered = results.filter(item => item.system === system || item.category === system);
    renderDictList(filtered, dictList);
  } catch (error) {
    // 如果搜索失败，尝试获取系统列表
    try {
      const systems = await getSystems();
      // 显示系统信息作为后备
      dictList.innerHTML = `
        <div class="dict-item">
          <span class="name">支持的系统: ${systems.join(', ')}</span>
        </div>
      `;
    } catch (e) {
      dictList.innerHTML = `
        <div class="error-msg">
          加载失败: ${error.message}
        </div>
      `;
    }
  }
}

/**
 * 渲染字典列表
 */
function renderDictList(items, container) {
  if (!items || items.length === 0) {
    container.innerHTML = `
      <div class="no-results">
        <div class="icon">📭</div>
        <p>暂无数据</p>
      </div>
    `;
    return;
  }

  const html = items.map(item => `
    <div class="dict-item">
      <span class="code">${escapeHtml(item.code || '')}</span>
      <span class="name">${escapeHtml(item.name || '')}</span>
      <span class="aliases">${escapeHtml((item.aliases || []).join(', '))}</span>
    </div>
  `).join('');

  container.innerHTML = html;
}

/**
 * 获取支持的系统列表
 */
async function getSystems() {
  const response = await fetch(`${API_BASE}/api/dict/systems`);

  if (!response.ok) {
    throw new Error(`HTTP ${response.status}: ${response.statusText}`);
  }

  const data = await response.json();

  if (!data.success) {
    throw new Error(data.error || '获取系统列表失败');
  }

  return data.data;
}

/**
 * 加载统计数据
 */
async function loadStats() {
  try {
    const response = await fetch(`${API_BASE}/api/stats`);

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`);
    }

    const data = await response.json();

    if (!data.success) {
      throw new Error(data.error || '获取统计失败');
    }

    updateStatsDisplay(data.data);
  } catch (error) {
    console.error('加载统计失败:', error);
    // 使用默认值
    updateStatsDisplay({
      total_requests: 0,
      exact_matches: 0,
      fuzzy_matches: 0,
      no_matches: 0,
      hit_rate: 0
    });
  }
}

/**
 * 更新统计显示
 */
function updateStatsDisplay(stats) {
  // 更新统计数字
  const statTotal = document.getElementById('statTotal');
  const statExact = document.getElementById('statExact');
  const statFuzzy = document.getElementById('statFuzzy');
  const statSystems = document.getElementById('statSystems');

  if (statTotal) {
    statTotal.textContent = stats.total_requests || 0;
  }

  // 计算精确匹配率和模糊匹配率
  const total = stats.total_requests || 0;
  const exact = stats.exact_matches || 0;
  const fuzzy = stats.fuzzy_matches || 0;
  const noMatch = stats.no_matches || 0;

  const exactRate = total > 0 ? Math.round((exact / total) * 100) : 0;
  const fuzzyRate = total > 0 ? Math.round((fuzzy / total) * 100) : 0;

  if (statExact) {
    statExact.textContent = `${exactRate}% (${exact})`;
  }

  if (statFuzzy) {
    statFuzzy.textContent = `${fuzzyRate}% (${fuzzy})`;
  }

  // 支持系统数
  if (statSystems) {
    const systems = stats.dictionaries || [];
    statSystems.textContent = systems.length > 0 ? systems.length : '-';
  }

  // 更新饼图
  updatePieChart(exactRate, fuzzyRate, total > 0 ? Math.round(((total - exact - fuzzy) / total) * 100) : 0);
}

/**
 * 更新饼图
 */
function updatePieChart(exactPercent, fuzzyPercent, noMatchPercent) {
  const pieChart = document.getElementById('pieChart');
  if (!pieChart) return;

  // 计算角度
  const exactAngle = exactPercent * 3.6; // 360 / 100 = 3.6
  const fuzzyAngle = fuzzyPercent * 3.6;
  const noMatchAngle = noMatchPercent * 3.6;

  // 使用 conic-gradient 构建饼图
  let gradient = '';
  let currentAngle = 0;

  if (exactPercent > 0) {
    gradient += `var(--success) ${currentAngle}deg ${currentAngle + exactAngle}deg`;
    currentAngle += exactAngle;
  }

  if (fuzzyPercent > 0) {
    gradient += `${currentAngle > 0 ? ', ' : ''}var(--warning) ${currentAngle}deg ${currentAngle + fuzzyAngle}deg`;
    currentAngle += fuzzyAngle;
  }

  if (noMatchPercent > 0) {
    gradient += `${currentAngle > 0 ? ', ' : ''}var(--secondary) ${currentAngle}deg ${currentAngle + noMatchAngle}deg`;
  }

  pieChart.style.background = `conic-gradient(${gradient})`;
}

/**
 * HTML 转义
 */
function escapeHtml(text) {
  if (!text) return '';
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', init);
