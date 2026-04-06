/**
 * map 命令 - 术语映射
 * 将源系统术语映射到目标系统
 */

import { Command } from 'commander';
import chalk from 'chalk';
import { spawn } from 'child_process';

export const mapCommand = new Command('map')
  .description('将源系统术语映射到目标系统')
  .argument('<term>', '要映射的术语')
  .requiredOption('-s, --source <system>', '源系统 (icd10, medical_insurance, lis, hospital_custom, his, nhc_standard, hospital_drug, his_billing)')
  .requiredOption('-t, --target <system>', '目标系统 (icd10, medical_insurance, lis, hospital_custom, his, nhc_standard, hospital_drug, his_billing)')
  .action(async (term: string, options) => {
    const { source, target } = options;

    console.log(chalk.blue('正在映射...'));
    console.log(chalk.gray(`  术语: ${term}`));
    console.log(chalk.gray(`  源系统: ${source} → 目标系统: ${target}`));
    console.log();

    try {
      const result = await callPythonMap(term, source, target);

      if (result.success) {
        displayMappingResult(result.data, term, source, target);
      } else {
        console.error(chalk.red('映射失败:'), result.error);
        process.exit(1);
      }
    } catch (error: any) {
      console.error(chalk.red('映射失败:'), error.message);
      process.exit(1);
    }
  });

interface MapResult {
  success: boolean;
  data?: {
    source: string;
    target: string;
    source_system: string;
    target_system: string;
    confidence: number;
    rule_type: string;
    mapping_path: string[];
  };
  error?: string;
}

function callPythonMap(term: string, source: string, target: string): Promise<MapResult> {
  return new Promise((resolve, reject) => {
    // Escape string for Python single-quoted string literal
    // Replace backslashes first, then single quotes
    const pythonEncode = (s: string): string => {
      return s.replace(/\\/g, '\\\\').replace(/'/g, "\\'");
    };

    const encodedTerm = pythonEncode(term);
    const encodedSource = pythonEncode(source);
    const encodedTarget = pythonEncode(target);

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

    # 执行映射
    term = '${encodedTerm}'
    source = '${encodedSource}'
    target = '${encodedTarget}'
    result = engine.map_term(term, source, target)

    print(json.dumps({"success": True, "data": result}, ensure_ascii=False))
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
      reject(new Error('映射超时（30秒）'));
    }, 30000);
  });
}

function displayMappingResult(result: MapResult['data'], originalTerm: string, source: string, target: string) {
  if (!result) {
    console.log(chalk.yellow('未找到映射结果'));
    console.log(chalk.gray(`  没有找到 "${originalTerm}" 从 ${source} 到 ${target} 的映射`));
    return;
  }

  const confidence = result.confidence || 0;
  const mappingType = result.rule_type || 'none';

  if (confidence === 0 || mappingType === 'none') {
    console.log(chalk.yellow('未找到映射结果'));
    console.log(chalk.gray(`  没有找到 "${originalTerm}" 从 ${source} 到 ${target} 的映射`));
    console.log();
    return;
  }

  console.log(chalk.green('✓ 映射成功'));
  console.log();

  // 映射类型颜色
  type ChalkFunction = (str: string) => string;
  const typeColors: Record<string, ChalkFunction> = {
    'exact': chalk.green,
    'fuzzy': chalk.yellow,
    'regex': chalk.cyan,
    'chain': chalk.magenta,
    'prefix': chalk.blue,
    'suffix': chalk.blue,
    'contains': chalk.blue,
  };
  const typeColor = typeColors[mappingType] || chalk.white;
  const typeLabel = typeColor(`[${mappingType}]`);
  const confidenceStr = chalk.gray(`置信度: ${(confidence * 100).toFixed(0)}%`);

  console.log(chalk.bold(`${originalTerm}`) + chalk.gray(' → ') + chalk.bold.white(`${result.target}`));
  console.log(`  ${typeLabel} ${confidenceStr}`);

  // 显示映射路径
  if (result.mapping_path && result.mapping_path.length > 0) {
    console.log(chalk.gray(`  路径: ${result.mapping_path.join(' → ')}`));
  }

  console.log();
  console.log(chalk.gray(`源系统: ${source} → 目标系统: ${target}`));
}