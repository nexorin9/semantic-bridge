/**
 * stats 命令 - 显示统计信息
 * 显示字典统计、映射规则统计、引擎状态
 */

import { Command } from 'commander';
import chalk from 'chalk';
import { spawn } from 'child_process';

export const statsCommand = new Command('stats')
  .description('显示当前字典统计、映射规则统计和引擎状态')
  .action(async () => {
    try {
      console.log(chalk.blue('正在获取统计信息...\n'));

      const result = await callPythonStats();

      if (result.success) {
        displayStats(result.data);
      } else {
        console.error(chalk.red('获取统计失败:'), result.error);
        process.exit(1);
      }
    } catch (error: any) {
      console.error(chalk.red('获取统计失败:'), error.message);
      process.exit(1);
    }
  });

interface StatsResult {
  success: boolean;
  data?: {
    dictionaries: Record<string, number>;
    mapping_rules: {
      total: number;
      by_type: Record<string, number>;
      by_source_target: Array<{
        source: string;
        target: string;
        count: number;
      }>;
    };
    engine: {
      version: string;
      status: string;
      loaded_dictionaries: number;
    };
  };
  error?: string;
}

function callPythonStats(): Promise<StatsResult> {
  return new Promise((resolve, reject) => {
    const pythonCode = `
import sys
import json
import yaml
sys.path.insert(0, '.')
from src.engine import SemanticBridgeEngine

try:
    engine = SemanticBridgeEngine()

    # 加载术语字典
    engine.load_dictionaries('data/sample_dictionaries')

    # 加载映射规则
    with open('data/mapping_rules.yaml', 'r', encoding='utf-8') as f:
        rules_data = yaml.safe_load(f)
        engine.mapper.load_rules_from_dict(rules_data)

    # 获取字典统计
    dict_systems = engine.dict_manager.get_available_systems()

    # 获取映射规则统计
    mapper_stats = engine.mapper.get_mapping_stats()

    # 获取规则列表并按源/目标系统分组
    rules = engine.mapper.get_rules()
    source_target_counts: dict = {}
    for rule in rules:
        key = f"{rule.get('source_system', 'unknown')} -> {rule.get('target_system', 'unknown')}"
        source_target_counts[key] = source_target_counts.get(key, 0) + 1

    by_source_target = []
    for key, count in source_target_counts.items():
        parts = key.split(' -> ')
        by_source_target.append({
            "source": parts[0] if len(parts) > 0 else key,
            "target": parts[1] if len(parts) > 1 else '',
            "count": count
        })

    result = {
        "success": True,
        "data": {
            "dictionaries": dict_systems,
            "mapping_rules": {
                "total": mapper_stats.get("total_rules", 0),
                "by_type": mapper_stats.get("by_type", {}),
                "by_source_target": by_source_target
            },
            "engine": {
                "version": "1.0.0",
                "status": "running",
                "loaded_dictionaries": len(dict_systems)
            }
        }
    }
    print(json.dumps(result, ensure_ascii=False))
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
      reject(new Error('统计获取超时（30秒）'));
    }, 30000);
  });
}

function displayStats(stats: StatsResult['data']) {
  if (!stats) {
    console.log(chalk.yellow('没有可用的统计信息'));
    return;
  }

  // 引擎状态
  console.log(chalk.bold('引擎状态'));
  console.log(chalk.gray('─'.repeat(40)));
  console.log(`  ${chalk.green('●')} ${chalk.white('状态:')} ${chalk.green(stats.engine.status)}`);
  console.log(`  ${chalk.white('版本:')} ${chalk.gray(stats.engine.version)}`);
  console.log(`  ${chalk.white('已加载字典:')} ${chalk.cyan(stats.engine.loaded_dictionaries)} 个`);
  console.log();

  // 字典统计
  console.log(chalk.bold('字典统计'));
  console.log(chalk.gray('─'.repeat(40)));

  type ChalkFunction = (str: string) => string;
  const dictColors: Record<string, ChalkFunction> = {
    'icd10': chalk.cyan,
    'medical_insurance': chalk.green,
    'lis': chalk.magenta,
    'hospital_custom': chalk.yellow,
  };

  if (stats.dictionaries && Object.keys(stats.dictionaries).length > 0) {
    let totalEntries = 0;
    for (const [system, count] of Object.entries(stats.dictionaries) as [string, number][]) {
      const color = dictColors[system] || chalk.white;
      const displayName = getSystemDisplayName(system);
      console.log(`  ${color('●')} ${chalk.white(displayName + ':')} ${chalk.bold(count.toString())} 条`);
      totalEntries += count;
    }
    console.log(chalk.gray(`  总计: ${totalEntries} 条术语`));
  } else {
    console.log(chalk.gray('  暂无字典数据'));
  }
  console.log();

  // 映射规则统计
  console.log(chalk.bold('映射规则统计'));
  console.log(chalk.gray('─'.repeat(40)));

  if (stats.mapping_rules) {
    console.log(`  ${chalk.white('总规则数:')} ${chalk.bold(stats.mapping_rules.total.toString())}`);

    if (stats.mapping_rules.by_type && Object.keys(stats.mapping_rules.by_type).length > 0) {
      console.log(chalk.gray('  按类型:'));
      const typeColors: Record<string, ChalkFunction> = {
        'exact': chalk.green,
        'fuzzy': chalk.yellow,
        'regex': chalk.cyan,
        'chain': chalk.magenta,
      };
      for (const [type, count] of Object.entries(stats.mapping_rules.by_type) as [string, number][]) {
        const color = typeColors[type] || chalk.white;
        console.log(`    ${color('●')} ${type}: ${count}`);
      }
    }

    if (stats.mapping_rules.by_source_target && stats.mapping_rules.by_source_target.length > 0) {
      console.log(chalk.gray('  按源/目标系统:'));
      for (const st of stats.mapping_rules.by_source_target.slice(0, 5)) {
        console.log(chalk.gray(`    ${st.source} → ${st.target}: ${st.count} 条`));
      }
    }
  } else {
    console.log(chalk.gray('  暂无映射规则数据'));
  }

  console.log();
}

function getSystemDisplayName(system: string): string {
  const names: Record<string, string> = {
    'icd10': 'ICD-10',
    'medical_insurance': '医保编码',
    'lis': 'LIS 检验码',
    'hospital_custom': '院内自定义',
    'his': 'HIS',
    'nhc_standard': '卫健委标准',
    'hospital_drug': '院内药品',
    'his_billing': 'HIS 计费',
  };
  return names[system] || system;
}