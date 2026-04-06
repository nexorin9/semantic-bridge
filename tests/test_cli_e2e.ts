/**
 * CLI 端到端集成测试
 * 测试 Node.js CLI 完整调用链：map 命令 → Python 引擎 → JSON 解析 → 彩色输出
 */

import { spawn, ChildProcess } from 'child_process';
import { resolve, join } from 'path';

// 项目根目录
const PROJECT_ROOT = join(__dirname, '..');

// 运行 CLI 命令的辅助函数 - 使用编译后的 JS
function runCLI(args: string[]): Promise<{ stdout: string; stderr: string; exitCode: number }> {
  return new Promise((resolve) => {
    const cliProcess: ChildProcess = spawn(
      'node',
      ['dist/cli/index.js', ...args],
      {
        cwd: PROJECT_ROOT,
        env: { ...process.env, FORCE_COLOR: '0' },
        shell: true,
      }
    );

    let stdout = '';
    let stderr = '';

    cliProcess.stdout?.on('data', (data: Buffer) => {
      stdout += data.toString();
    });

    cliProcess.stderr?.on('data', (data: Buffer) => {
      stderr += data.toString();
    });

    cliProcess.on('close', (code: number | null) => {
      resolve({
        stdout: stdout.trim(),
        stderr: stderr.trim(),
        exitCode: code ?? 0,
      });
    });

    cliProcess.on('error', (err: Error) => {
      stderr += err.message;
      resolve({ stdout, stderr, exitCode: 1 });
    });

    // 60秒超时
    setTimeout(() => {
      cliProcess.kill();
      resolve({ stdout, stderr, exitCode: 124 });
    }, 60000);
  });
}

// 测试 CLI help 输出
async function testCLIHelp(): Promise<boolean> {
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

// 测试 map 命令基本执行
async function testMapCommand(): Promise<boolean> {
  console.log('测试 map 命令基本执行...');

  const result = await runCLI(['map', '心力衰竭', '--source', 'icd10', '--target', 'his']);

  if (result.exitCode !== 0) {
    console.error(`  [失败] map 命令退出码错误: ${result.exitCode}`);
    return false;
  }

  if (!result.stdout.includes('心力衰竭') && !result.stdout.includes('未找到')) {
    console.error('  [失败] map 命令输出缺少映射结果');
    return false;
  }

  console.log('  [通过] map 命令执行成功');
  return true;
}

// 测试 dict list 命令
async function testDictListCommand(): Promise<boolean> {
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
    return false;
  }

  console.log('  [通过] dict list 命令执行成功');
  return true;
}

// 测试 dict search 命令
async function testDictSearchCommand(): Promise<boolean> {
  console.log('测试 dict search 命令...');

  const result = await runCLI(['dict', 'search', '心衰']);

  if (result.exitCode !== 0 && !result.stdout.includes('没有找到')) {
    console.error(`  [失败] dict search 退出码错误: ${result.exitCode}`);
    return false;
  }

  console.log('  [通过] dict search 命令执行成功');
  return true;
}

// 测试 stats 命令
async function testStatsCommand(): Promise<boolean> {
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

// 测试 serve 命令帮助
async function testServeCommand(): Promise<boolean> {
  console.log('测试 serve 命令帮助...');

  const result = await runCLI(['serve', '--help']);

  if (result.exitCode !== 0 && !result.stdout.includes('serve')) {
    console.error('  [失败] serve 命令帮助异常');
    return false;
  }

  console.log('  [通过] serve 命令帮助正常');
  return true;
}

// 主测试函数
async function runAllTests(): Promise<void> {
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

  const results: { name: string; passed: boolean }[] = [];

  for (const test of tests) {
    try {
      const passed = await test.fn();
      results.push({ name: test.name, passed });
    } catch (error: unknown) {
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
    console.log('\n所有 CLI E2E 测试通过！');
    process.exit(0);
  } else {
    console.log('\n部分测试失败。');
    process.exit(1);
  }
}

// 运行测试
runAllTests().catch((error: unknown) => {
  console.error('测试执行失败:', error);
  process.exit(1);
});