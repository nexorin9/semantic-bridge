#!/usr/bin/env node
/**
 * Semantic Bridge CLI - 主入口
 * 医疗机构语义互操作中间层的命令行接口
 */

import { Command } from 'commander';
import chalk from 'chalk';
import { mapCommand } from './commands/map';
import { dictCommand } from './commands/dict';
import { statsCommand } from './commands/stats';
import { serveCommand } from './commands/serve';

const program = new Command();

// 设置 CLI 元数据
program
  .name('semantic-bridge')
  .description('医疗机构语义互操作中间层 — 在 HIS/LIS/医保/电子病历系统之间构建语义解析桥梁')
  .version('1.0.0')
  .addHelpText('after', `
示例用法:
  $ semantic-bridge map "心力衰竭" --source icd10 --target his
  $ semantic-bridge dict list
  $ semantic-bridge dict search "心梗"
  $ semantic-bridge stats
  $ semantic-bridge serve
`);

// 注册 map 命令
program.addCommand(mapCommand);

// 注册 dict 命令组
program.addCommand(dictCommand);

// 注册 stats 命令
program.addCommand(statsCommand);

// 注册 serve 命令
program.addCommand(serveCommand);

// 全局错误处理
process.on('uncaughtException', (err) => {
  console.error(chalk.red('未捕获的异常:'), err.message);
  process.exit(1);
});

process.on('unhandledRejection', (reason, promise) => {
  console.error(chalk.red('未处理的 Promise 拒绝:'), reason);
  process.exit(1);
});

// 解析命令行参数
program.parse(process.argv);

// 如果没有传入任何命令，显示帮助信息
if (!process.argv.slice(2).length) {
  program.outputHelp();
}