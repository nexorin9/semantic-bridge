/**
 * CLI 端到端集成测试
 */

const { spawn } = require('child_process');
const path = require('path');

const PROJECT_ROOT = path.join(__dirname, '..');

function runCLI(args) {
  return new Promise((resolve) => {
    const cliProcess = spawn('node', ['dist/cli/index.js', ...args], {
      cwd: PROJECT_ROOT,
      env: { ...process.env, FORCE_COLOR: '0' },
      shell: true
    });

    let stdout = '';
    let stderr = '';

    cliProcess.stdout.on('data', (data) => { stdout += data.toString(); });
    cliProcess.stderr.on('data', (data) => { stderr += data.toString(); });

    cliProcess.on('close', (code) => {
      resolve({ stdout: stdout.trim(), stderr: stderr.trim(), exitCode: code ?? 0 });
    });

    cliProcess.on('error', (err) => {
      resolve({ stdout, stderr: err.message, exitCode: 1 });
    });

    // 60秒超时
    setTimeout(() => {
      cliProcess.kill();
      resolve({ stdout, stderr, exitCode: 124 });
    }, 60000);
  });
}

async function testCLIHelp() {
  console.log('测试 CLI help 输出...');
  const result = await runCLI(['--help']);
  if (result.exitCode !== 0) {
    console.error(`  [失败] help 退出码错误: ${result.exitCode}`);
    return false;
  }
  const hasName = result.stdout.includes('semantic-bridge');
  const hasMapCommand = result.stdout.includes('map');
  const hasDictCommand = result.stdout.includes('dict');
  const hasStatsCommand = result.stdout.includes('stats');
  const hasServeCommand = result.stdout.includes('serve');

  if (!hasName || !hasMapCommand || !hasDictCommand || !hasStatsCommand || !hasServeCommand) {
    console.error('  [失败] help 输出缺少关键命令');
    return false;
  }
  console.log('  [通过] CLI help 输出正确');
  return true;
}

async function testMapCommand() {
  console.log('测试 map 命令基本执行...');
  const result = await runCLI(['map', '心力衰竭', '--source', 'icd10', '--target', 'his']);

  if (result.exitCode !== 0) {
    console.error(`  [失败] map 命令退出码错误: ${result.exitCode}`);
    console.error(`  stderr: ${result.stderr}`);
    return false;
  }

  if (!result.stdout.includes('心力衰竭') && !result.stdout.includes('未找到')) {
    console.error('  [失败] map 命令输出缺少映射结果');
    console.error(`  输出: ${result.stdout.substring(0, 200)}`);
    return false;
  }
  console.log('  [通过] map 命令执行成功');
  return true;
}

async function testDictListCommand() {
  console.log('测试 dict list 命令...');
  const result = await runCLI(['dict', 'list']);

  if (result.exitCode !== 0) {
    console.error(`  [失败] dict list 退出码错误: ${result.exitCode}`);
    return false;
  }

  const hasIcd10 = result.stdout.includes('ICD-10') || result.stdout.includes('icd10');
  const hasLis = result.stdout.includes('LIS') || result.stdout.includes('lis');

  if (!hasIcd10 && !hasLis) {
    console.error('  [失败] dict list 输出缺少字典系统信息');
    console.error(`  输出: ${result.stdout.substring(0, 200)}`);
    return false;
  }
  console.log('  [通过] dict list 命令执行成功');
  return true;
}

async function testDictSearchCommand() {
  console.log('测试 dict search 命令...');
  const result = await runCLI(['dict', 'search', '心衰']);

  if (result.exitCode !== 0 && !result.stdout.includes('没有找到')) {
    console.error(`  [失败] dict search 退出码错误: ${result.exitCode}`);
    return false;
  }
  console.log('  [通过] dict search 命令执行成功');
  return true;
}

async function testStatsCommand() {
  console.log('测试 stats 命令...');
  const result = await runCLI(['stats']);

  if (result.exitCode !== 0) {
    console.error(`  [失败] stats 退出码错误: ${result.exitCode}`);
    return false;
  }

  if (result.stdout.length === 0) {
    console.error('  [失败] stats 命令无输出');
    return false;
  }
  console.log('  [通过] stats 命令执行成功');
  return true;
}

async function testServeCommand() {
  console.log('测试 serve 命令帮助...');
  const result = await runCLI(['serve', '--help']);

  if (result.exitCode !== 0 && !result.stdout.includes('serve')) {
    console.error('  [失败] serve 命令帮助异常');
    return false;
  }
  console.log('  [通过] serve 命令帮助正常');
  return true;
}

async function main() {
  console.log('='.repeat(50));
  console.log('CLI 端到端集成测试');
  console.log('='.repeat(50));
  console.log();

  const tests = [
    { name: 'CLI Help', fn: testCLIHelp },
    { name: 'Map 命令', fn: testMapCommand },
    { name: 'Dict List 命令', fn: testDictListCommand },
    { name: 'Dict Search 命令', fn: testDictSearchCommand },
    { name: 'Stats 命令', fn: testStatsCommand },
    { name: 'Serve 命令', fn: testServeCommand },
  ];

  const results = [];

  for (const test of tests) {
    try {
      const passed = await test.fn();
      results.push({ name: test.name, passed });
    } catch (error) {
      console.error(`  [失败] 测试异常: ${error.message}`);
      results.push({ name: test.name, passed: false });
    }
    console.log();
  }

  console.log('='.repeat(50));
  console.log('测试总结');
  console.log('='.repeat(50));

  const passedCount = results.filter(r => r.passed).length;
  const totalCount = results.length;

  for (const result of results) {
    const status = result.passed ? '[通过]' : '[失败]';
    console.log(`  ${status} ${result.name}`);
  }

  console.log();
  console.log(`总计: ${passedCount}/${totalCount} 通过`);

  if (passedCount === totalCount) {
    console.log('\n所有 CLI E2E 测试通过！');
    process.exit(0);
  } else {
    console.log('\n部分测试失败。');
    process.exit(1);
  }
}

main().catch((error) => {
  console.error('测试执行失败:', error);
  process.exit(1);
});