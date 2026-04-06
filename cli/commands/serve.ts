/**
 * serve 命令 - 启动 Web API 服务器
 * 启动 Express API 服务器，托管 Web 界面
 */

import { Command } from 'commander';
import chalk from 'chalk';
import { spawn, ChildProcess } from 'child_process';
import path from 'path';

export const serveCommand = new Command('serve')
  .description('启动 Web API 服务器')
  .option('-p, --port <port>', '服务器端口', '3000')
  .option('-h, --host <host>', '服务器主机', 'localhost')
  .action(async (options) => {
    const port = options.port || '3000';
    const host = options.host || 'localhost';

    console.log(chalk.blue('正在启动 Web API 服务器...\n'));

    // 检查 API 服务器文件是否存在
    const apiPath = path.join(__dirname, '..', '..', 'dist', 'api', 'index.js');
    const apiSrcPath = path.join(__dirname, '..', '..', 'api', 'index.ts');

    // 尝试编译 TypeScript
    console.log(chalk.gray('检查 TypeScript 编译状态...'));

    const tscProcess = spawn('npx', ['tsc', '--version'], {
      cwd: path.join(__dirname, '..', '..'),
      shell: true,
    });

    tscProcess.on('close', async (code) => {
      if (code !== 0) {
        console.error(chalk.red('TypeScript 编译器不可用，请确保已安装依赖'));
        process.exit(1);
        return;
      }

      // 尝试启动 API 服务器
      try {
        await startApiServer(port, host);
      } catch (error: any) {
        console.error(chalk.red('启动服务器失败:'), error.message);
        process.exit(1);
      }
    });
  });

function startApiServer(port: string, host: string): Promise<void> {
  return new Promise((resolve, reject) => {
    const apiPath = path.join(__dirname, '..', '..', 'api', 'index.ts');

    console.log(chalk.gray(`启动 API 服务器: http://${host}:${port}`));
    console.log(chalk.gray('按 Ctrl+C 停止服务器\n'));

    // 使用 ts-node 直接运行 API 服务器
    const serverProcess: ChildProcess = spawn('npx', ['ts-node', apiPath], {
      cwd: path.join(__dirname, '..', '..'),
      shell: true,
      env: {
        ...process.env,
        PORT: port,
        HOST: host,
      },
      stdio: 'pipe',
    });

    serverProcess.stdout?.on('data', (data) => {
      const output = data.toString();
      process.stdout.write(chalk.gray(output));

      // 检测服务器是否启动成功
      if (output.includes('listening') || output.includes('started') || output.includes('running')) {
        console.log(chalk.green('\n✓ API 服务器启动成功'));
        console.log(chalk.blue(`  Web 界面: http://${host}:${port}`));
        console.log(chalk.blue(`  API 端点: http://${host}:${port}/api`));
        console.log(chalk.gray('\n按 Ctrl+C 停止服务器\n'));
      }
    });

    serverProcess.stderr?.on('data', (data) => {
      const output = data.toString();
      // 忽略某些常见警告
      if (!output.includes('TS5055') && !output.includes('experimentalWarning')) {
        process.stderr.write(chalk.yellow(output));
      }
    });

    serverProcess.on('error', (error) => {
      reject(error);
    });

    serverProcess.on('close', (code) => {
      if (code !== 0 && code !== null) {
        console.log(chalk.red(`\n服务器进程退出，退出码: ${code}`));
      }
      process.exit(0);
    });

    // 优雅退出
    process.on('SIGINT', () => {
      console.log(chalk.yellow('\n正在停止服务器...'));
      serverProcess.kill('SIGTERM');
      setTimeout(() => {
        process.exit(0);
      }, 1000);
    });

    resolve();
  });
}