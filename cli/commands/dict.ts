/**
 * dict 命令组 - 字典管理
 * 列出、搜索、添加术语字典
 */

import { Command } from 'commander';
import chalk from 'chalk';
import { spawn } from 'child_process';
import path from 'path';

export const dictCommand = new Command('dict')
  .description('字典管理命令组');

// dict list 子命令
dictCommand
  .command('list')
  .description('列出所有已加载的字典及其条目数')
  .action(async () => {
    try {
      const result = await callPythonDict('list');

      if (result.success) {
        displayDictList(result.data);
      } else {
        console.error(chalk.red('获取字典列表失败:'), result.error);
        process.exit(1);
      }
    } catch (error: any) {
      console.error(chalk.red('获取字典列表失败:'), error.message);
      process.exit(1);
    }
  });

// dict search 子命令
dictCommand
  .command('search')
  .description('在指定字典中搜索术语')
  .argument('<query>', '搜索关键词')
  .option('-s, --system <system>', '指定系统 (icd10, medical_insurance, lis, hospital_custom)', 'all')
  .action(async (query: string, options) => {
    try {
      const result = await callPythonDict('search', query, options.system);

      if (result.success) {
        displaySearchResults(result.data, query);
      } else {
        console.error(chalk.red('搜索失败:'), result.error);
        process.exit(1);
      }
    } catch (error: any) {
      console.error(chalk.red('搜索失败:'), error.message);
      process.exit(1);
    }
  });

// dict add 子命令
dictCommand
  .command('add')
  .description('交互式添加术语到指定字典')
  .option('-s, --system <system>', '目标系统 (icd10, medical_insurance, lis, hospital_custom)')
  .option('-c, --code <code>', '术语编码')
  .option('-n, --name <name>', '术语名称')
  .option('-a, --alias <alias>', '别名 (多个用逗号分隔)', '')
  .action(async (options) => {
    // 如果没有提供参数，显示交互式提示
    if (!options.system || !options.code || !options.name) {
      console.log(chalk.yellow('请提供 --system, --code, --name 参数'));
      console.log(chalk.gray('示例: semantic-bridge dict add --system icd10 --code A01.0 --name "霍乱" --alias "01"'));
      process.exit(1);
    }

    try {
      const aliases = options.alias ? options.alias.split(',').map((s: string) => s.trim()) : [];
      const result = await callPythonDict('add', options.code, options.name, options.system, aliases);

      if (result.success) {
        console.log(chalk.green('✓ 术语添加成功'));
        console.log(chalk.gray(`  系统: ${options.system}`));
        console.log(chalk.gray(`  编码: ${options.code}`));
        console.log(chalk.gray(`  名称: ${options.name}`));
        if (aliases.length > 0) {
          console.log(chalk.gray(`  别名: ${aliases.join(', ')}`));
        }
      } else {
        console.error(chalk.red('添加失败:'), result.error);
        process.exit(1);
      }
    } catch (error: any) {
      console.error(chalk.red('添加失败:'), error.message);
      process.exit(1);
    }
  });

interface DictResult {
  success: boolean;
  data?: any;
  error?: string;
}

function callPythonDict(action: string, ...args: string[]): Promise<DictResult> {
  return new Promise((resolve, reject) => {
    let pythonCode = `
import sys
sys.path.insert(0, '.')
from src.dict_manager import TerminologyDictManager
import json

try:
    manager = TerminologyDictManager()
    manager.load_from_directory('data/sample_dictionaries')

    action = "${action}"
`;

    switch (action) {
      case 'list':
        pythonCode += `
    systems = manager.get_available_systems()
    print(json.dumps({"success": True, "data": systems}, ensure_ascii=False))
`;
        break;

      case 'search':
        pythonCode += `
    query = "${args[0]}"
    system = "${args[1]}" if len("${args[1]}") > 0 and "${args[1]}" != "all" else None
    results = manager.search(query, system)
    print(json.dumps({"success": True, "data": results}, ensure_ascii=False))
`;
        break;

      case 'add':
        pythonCode += `
    code = "${args[0]}"
    name = "${args[1]}"
    system = "${args[2]}"
    aliases = ${JSON.stringify(args.slice(3).filter(a => a.length > 0))}
    manager.add_entry(system, code, name, aliases)
    print(json.dumps({"success": True}, ensure_ascii=False))
`;
        break;

      default:
        pythonCode += `
    print(json.dumps({"success": False, "error": "Unknown action"}, ensure_ascii=False))
`;
    }

    pythonCode += `
except Exception as e:
    print(json.dumps({"success": False, "error": str(e)}, ensure_ascii=False))
`;

    const pythonProcess = spawn('python', ['-c', pythonCode]);

    let stdout = '';
    let stderr = '';

    pythonProcess.stdout.on('data', (data) => {
      stdout += data.toString();
    });

    pythonProcess.stderr.on('data', (data) => {
      stderr += data.toString();
    });

    pythonProcess.on('close', (code) => {
      if (code !== 0) {
        reject(new Error(`Python 进程退出码: ${code}\n${stderr}`));
        return;
      }

      try {
        const result = JSON.parse(stdout.trim());
        resolve(result);
      } catch (e) {
        reject(new Error(`JSON 解析失败: ${stdout}\n${stderr}`));
      }
    });

    // 设置超时（30秒）
    setTimeout(() => {
      pythonProcess.kill();
      reject(new Error('操作超时（30秒）'));
    }, 30000);
  });
}

function displayDictList(systems: any) {
  if (!systems || Object.keys(systems).length === 0) {
    console.log(chalk.yellow('没有已加载的字典'));
    return;
  }

  console.log(chalk.bold('\n已加载的字典系统:\n'));

  // 系统颜色映射
  type ChalkFunction = (str: string) => string;
  const systemColors: Record<string, ChalkFunction> = {
    'icd10': chalk.cyan,
    'medical_insurance': chalk.green,
    'lis': chalk.magenta,
    'hospital_custom': chalk.yellow,
  };

  for (const [systemName, count] of Object.entries(systems) as [string, number][]) {
    const color = systemColors[systemName] || chalk.white;
    const displayName = getSystemDisplayName(systemName);
    console.log(`  ${color('●')} ${chalk.bold(displayName)} ${chalk.gray(`(${count} 条)`)}`);
  }

  console.log();
}

function displaySearchResults(results: any, query: string) {
  if (!results || results.length === 0) {
    console.log(chalk.yellow(`没有找到与 "${query}" 相关的术语`));
    return;
  }

  console.log(chalk.bold(`\n找到 ${results.length} 个相关术语:\n`));

  for (const item of results) {
    console.log(`  ${chalk.cyan(item.code)} ${chalk.white(item.name)}`);
    if (item.aliases && item.aliases.length > 0) {
      console.log(chalk.gray(`    别名: ${item.aliases.join(', ')}`));
    }
    if (item.system) {
      console.log(chalk.gray(`    系统: ${getSystemDisplayName(item.system)}`));
    }
    console.log();
  }
}

function getSystemDisplayName(system: string): string {
  const names: Record<string, string> = {
    'icd10': 'ICD-10 编码',
    'medical_insurance': '医保编码',
    'lis': 'LIS 检验码',
    'hospital_custom': '院内自定义码',
    'his': 'HIS 编码',
    'nhc_standard': '卫健委标准',
    'hospital_drug': '院内药品',
    'his_billing': 'HIS 计费项',
  };
  return names[system] || system;
}