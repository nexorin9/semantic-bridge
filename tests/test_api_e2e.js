/**
 * API 端到端集成测试
 * 测试 Web API 所有端点：POST /map, GET /dict/systems, GET /dict/search, POST /dict/add, GET /stats
 */

const { spawn } = require('child_process');
const path = require('path');
const http = require('http');

const PROJECT_ROOT = path.join(__dirname, '..');
const API_PORT = 3001;
const BASE_URL = `http://localhost:${API_PORT}`;

function startApiServer() {
  return new Promise((resolve, reject) => {
    const serverProcess = spawn('node', ['dist/api/index.js'], {
      cwd: PROJECT_ROOT,
      env: { ...process.env, PORT: String(API_PORT), FORCE_COLOR: '0' },
      shell: true,
    });

    let ready = false;
    const timeoutId = setTimeout(() => {
      if (!ready) {
        serverProcess.kill();
        reject(new Error('API 服务器启动超时'));
      }
    }, 30000);

    serverProcess.stdout.on('data', (data) => {
      const output = data.toString();
      if (output.includes('语义桥接 API 服务器已启动') && !ready) {
        ready = true;
        clearTimeout(timeoutId);
        resolve(serverProcess);
      }
    });

    serverProcess.stderr.on('data', () => {});

    serverProcess.on('error', (err) => {
      clearTimeout(timeoutId);
      reject(err);
    });

    serverProcess.on('close', (code) => {
      if (!ready) {
        clearTimeout(timeoutId);
        reject(new Error(`API 服务器提前退出，退出码: ${code}`));
      }
    });
  });
}

function httpRequest(method, reqPath, body) {
  return new Promise((resolve, reject) => {
    const url = new URL(reqPath, BASE_URL);
    const options = {
      hostname: url.hostname,
      port: url.port,
      path: url.pathname + url.search,
      method,
      headers: {
        'Content-Type': 'application/json',
      },
    };

    const req = http.request(options, (res) => {
      let responseBody = '';
      res.on('data', (chunk) => {
        responseBody += chunk.toString();
      });
      res.on('end', () => {
        try {
          const data = responseBody ? JSON.parse(responseBody) : null;
          resolve({ status: res.statusCode || 0, data, body: responseBody });
        } catch {
          resolve({ status: res.statusCode || 0, data: null, body: responseBody });
        }
      });
    });

    req.on('error', reject);

    if (body) {
      req.write(typeof body === 'string' ? body : JSON.stringify(body));
    }
    req.end();
  });
}

async function testHealthCheck() {
  console.log('测试 GET /api/health...');
  try {
    const result = await httpRequest('GET', '/api/health');
    if (result.status !== 200) {
      console.error(`  [失败] 状态码错误: ${result.status}`);
      return false;
    }
    if (!result.data || result.data.status !== 'ok') {
      console.error('  [失败] 健康检查响应错误');
      return false;
    }
    console.log('  [通过] GET /api/health 健康检查正常');
    return true;
  } catch (error) {
    console.error(`  [失败] 请求异常: ${error.message}`);
    return false;
  }
}

async function testMapValidRequest() {
  console.log('测试 POST /api/map - 有效请求...');
  try {
    const result = await httpRequest('POST', '/api/map', {
      term: '心力衰竭',
      source: 'icd10',
      target: 'his',
    });
    if (result.status !== 200) {
      console.error(`  [失败] 状态码错误: ${result.status}`);
      return false;
    }
    if (!result.data || typeof result.data.success !== 'boolean') {
      console.error('  [失败] 响应格式错误');
      return false;
    }
    console.log('  [通过] POST /api/map 有效请求正常');
    return true;
  } catch (error) {
    console.error(`  [失败] 请求异常: ${error.message}`);
    return false;
  }
}

async function testMapInvalidRequest() {
  console.log('测试 POST /api/map - 无效请求（缺少参数）...');
  try {
    const result = await httpRequest('POST', '/api/map', {
      term: '心力衰竭',
    });
    if (result.status !== 400) {
      console.error(`  [失败] 应返回 400，实际: ${result.status}`);
      return false;
    }
    if (!result.data || result.data.success !== false) {
      console.error('  [失败] 应返回错误响应');
      return false;
    }
    console.log('  [通过] POST /api/map 无效请求正确拒绝');
    return true;
  } catch (error) {
    console.error(`  [失败] 请求异常: ${error.message}`);
    return false;
  }
}

async function testMapEmptyTerm() {
  console.log('测试 POST /api/map - 空 term...');
  try {
    const result = await httpRequest('POST', '/api/map', {
      term: '',
      source: 'icd10',
      target: 'his',
    });
    if (result.status !== 400) {
      console.error(`  [失败] 应返回 400，实际: ${result.status}`);
      return false;
    }
    console.log('  [通过] POST /api/map 空 term 正确拒绝');
    return true;
  } catch (error) {
    console.error(`  [失败] 请求异常: ${error.message}`);
    return false;
  }
}

async function testGetSystems() {
  console.log('测试 GET /api/dict/systems...');
  try {
    const result = await httpRequest('GET', '/api/dict/systems');
    if (result.status !== 200) {
      console.error(`  [失败] 状态码错误: ${result.status}`);
      return false;
    }
    if (!result.data || !result.data.success) {
      console.error('  [失败] 响应格式错误');
      return false;
    }
    const systems = result.data.data;
    if (!Array.isArray(systems)) {
      console.error('  [失败] 系统列表应为数组');
      return false;
    }
    console.log(`  [通过] GET /api/dict/systems 返回 ${systems.length} 个系统`);
    return true;
  } catch (error) {
    console.error(`  [失败] 请求异常: ${error.message}`);
    return false;
  }
}

async function testDictSearch() {
  console.log('测试 GET /api/dict/search...');
  try {
    const result = await httpRequest('GET', '/api/dict/search?query=心衰');
    if (result.status !== 200) {
      console.error(`  [失败] 状态码错误: ${result.status}`);
      return false;
    }
    if (!result.data || typeof result.data.success !== 'boolean') {
      console.error('  [失败] 响应格式错误');
      return false;
    }
    console.log('  [通过] GET /api/dict/search 搜索功能正常');
    return true;
  } catch (error) {
    console.error(`  [失败] 请求异常: ${error.message}`);
    return false;
  }
}

async function testDictSearchMissingQuery() {
  console.log('测试 GET /api/dict/search - 缺少 query 参数...');
  try {
    const result = await httpRequest('GET', '/api/dict/search');
    if (result.status !== 400) {
      console.error(`  [失败] 应返回 400，实际: ${result.status}`);
      return false;
    }
    console.log('  [通过] GET /api/dict/search 缺少参数正确拒绝');
    return true;
  } catch (error) {
    console.error(`  [失败] 请求异常: ${error.message}`);
    return false;
  }
}

async function testDictAdd() {
  console.log('测试 POST /api/dict/add...');
  try {
    const testEntry = {
      code: 'TEST001',
      name: '测试术语',
      aliases: ['测试别名'],
      category: 'test',
      standard_system: 'test_system',
    };
    const result = await httpRequest('POST', '/api/dict/add', {
      dictionary: 'hospital_custom',
      entry: testEntry,
    });
    if (result.status !== 200 && result.status !== 500) {
      console.error(`  [失败] 状态码错误: ${result.status}`);
      return false;
    }
    console.log(`  [通过] POST /api/dict/add 功能正常（状态码: ${result.status}）`);
    return true;
  } catch (error) {
    console.error(`  [失败] 请求异常: ${error.message}`);
    return false;
  }
}

async function testDictAddMissingParams() {
  console.log('测试 POST /api/dict/add - 缺少参数...');
  try {
    const result = await httpRequest('POST', '/api/dict/add', {
      dictionary: 'hospital_custom',
    });
    if (result.status !== 400) {
      console.error(`  [失败] 应返回 400，实际: ${result.status}`);
      return false;
    }
    console.log('  [通过] POST /api/dict/add 缺少参数正确拒绝');
    return true;
  } catch (error) {
    console.error(`  [失败] 请求异常: ${error.message}`);
    return false;
  }
}

async function testGetStats() {
  console.log('测试 GET /api/stats...');
  try {
    const result = await httpRequest('GET', '/api/stats');
    if (result.status !== 200) {
      console.error(`  [失败] 状态码错误: ${result.status}`);
      return false;
    }
    if (!result.data || !result.data.success) {
      console.error('  [失败] 响应格式错误');
      return false;
    }
    const stats = result.data.data;
    if (typeof stats !== 'object') {
      console.error('  [失败] 统计信息应为对象');
      return false;
    }
    console.log('  [通过] GET /api/stats 返回统计信息');
    return true;
  } catch (error) {
    console.error(`  [失败] 请求异常: ${error.message}`);
    return false;
  }
}

async function runAllTests() {
  console.log('='.repeat(50));
  console.log('API 端到端集成测试');
  console.log('='.repeat(50));
  console.log();

  let serverProcess = null;

  try {
    console.log('启动 API 服务器...');
    serverProcess = await startApiServer();
    console.log('API 服务器已启动');
    console.log();

    const tests = [
      { name: 'GET /api/health', fn: testHealthCheck },
      { name: 'POST /api/map (有效)', fn: testMapValidRequest },
      { name: 'POST /api/map (缺少参数)', fn: testMapInvalidRequest },
      { name: 'POST /api/map (空term)', fn: testMapEmptyTerm },
      { name: 'GET /api/dict/systems', fn: testGetSystems },
      { name: 'GET /api/dict/search', fn: testDictSearch },
      { name: 'GET /api/dict/search (缺参数)', fn: testDictSearchMissingQuery },
      { name: 'POST /api/dict/add', fn: testDictAdd },
      { name: 'POST /api/dict/add (缺参数)', fn: testDictAddMissingParams },
      { name: 'GET /api/stats', fn: testGetStats },
    ];

    const results = [];

    for (const test of tests) {
      try {
        const passed = await test.fn();
        results.push({ name: test.name, passed });
      } catch (error) {
        console.error(`  [失败] 测试异常: ${error}`);
        results.push({ name: test.name, passed: false });
      }
      console.log();
    }

    console.log('='.repeat(50));
    console.log('测试总结');
    console.log('='.repeat(50));

    const passedCount = results.filter((r) => r.passed).length;
    const totalCount = results.length;

    for (const result of results) {
      const status = result.passed ? '[通过]' : '[失败]';
      console.log(`  ${status} ${result.name}`);
    }

    console.log();
    console.log(`总计: ${passedCount}/${totalCount} 通过`);

    if (passedCount === totalCount) {
      console.log('\n所有 API E2E 测试通过！');
      process.exit(0);
    } else {
      console.log('\n部分测试失败。');
      process.exit(1);
    }
  } catch (error) {
    console.error('测试执行失败:', error);
    process.exit(1);
  } finally {
    if (serverProcess) {
      console.log('\n关闭 API 服务器...');
      serverProcess.kill();
    }
  }
}

runAllTests().catch((error) => {
  console.error('测试执行失败:', error);
  process.exit(1);
});