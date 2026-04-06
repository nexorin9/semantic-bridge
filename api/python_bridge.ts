/**
 * Python Bridge - API 服务器与 Python 引擎之间的桥梁
 * 处理 child_process 调用、JSON 序列化/反序列化、错误传播、超时控制
 */

import { spawn, ChildProcess } from 'child_process';
import * as path from 'path';

const TIMEOUT_MS = 30000;

export interface PythonBridgeOptions {
  scriptPath?: string;
  timeoutMs?: number;
}

/**
 * 调用 Python 引擎的通用方法
 * @param method - 要调用的方法名
 * @param args - 方法参数
 * @param options - 可选配置
 * @returns Promise<any> - Python 引擎返回的结果
 */
export async function callPythonEngine(
  method: string,
  args: Record<string, any>,
  options?: PythonBridgeOptions
): Promise<any> {
  const scriptPath = options?.scriptPath ||
    path.join(__dirname, '..', '..', 'scripts', 'api_helper.py');
  const timeoutMs = options?.timeoutMs || TIMEOUT_MS;

  return new Promise((resolve, reject) => {
    const pythonProcess: ChildProcess = spawn('python', [scriptPath]);

    let stdout = '';
    let stderr = '';
    let timeoutId: NodeJS.Timeout;

    // 设置超时
    timeoutId = setTimeout(() => {
      pythonProcess.kill();
      reject(new Error(`执行超时（${timeoutMs / 1000}秒）`));
    }, timeoutMs);

    pythonProcess.stdout?.on('data', (data) => {
      stdout += data.toString();
    });

    pythonProcess.stderr?.on('data', (data) => {
      stderr += data.toString();
    });

    pythonProcess.on('close', (code) => {
      clearTimeout(timeoutId);

      if (code !== 0) {
        reject(new Error(`Python 进程退出码: ${code}\n${stderr}`));
        return;
      }

      try {
        const result = JSON.parse(stdout.trim());
        // 检查 Python 层面的错误
        if (result && result.success === false) {
          reject(new Error(result.error || 'Python 引擎返回错误'));
          return;
        }
        resolve(result);
      } catch (e: any) {
        reject(new Error(`JSON 解析失败: ${stdout}\n${stderr}`));
      }
    });

    pythonProcess.on('error', (err) => {
      clearTimeout(timeoutId);
      reject(new Error(`启动 Python 进程失败: ${err.message}`));
    });

    // 发送请求到 Python 进程
    const request = JSON.stringify({ method, args });
    pythonProcess.stdin?.write(request + '\n');
    pythonProcess.stdin?.end();
  });
}

/**
 * PythonBridge 类 - 提供面向对象的调用方式
 */
export class PythonBridge {
  private scriptPath: string;
  private timeoutMs: number;

  constructor(options?: PythonBridgeOptions) {
    this.scriptPath = options?.scriptPath ||
      path.join(__dirname, '..', '..', 'scripts', 'api_helper.py');
    this.timeoutMs = options?.timeoutMs || TIMEOUT_MS;
  }

  /**
   * 调用 Python 引擎方法
   */
  async call(method: string, args: Record<string, any> = {}): Promise<any> {
    return callPythonEngine(method, args, {
      scriptPath: this.scriptPath,
      timeoutMs: this.timeoutMs
    });
  }

  /**
   * 术语映射
   */
  async mapTerm(term: string, source: string, target: string): Promise<any> {
    return this.call('map_term', { term, source, target });
  }

  /**
   * 获取支持的系统列表
   */
  async getSupportedSystems(): Promise<any> {
    return this.call('get_supported_systems', {});
  }

  /**
   * 搜索字典
   */
  async searchDictionary(query: string): Promise<any> {
    return this.call('search_dictionary', { query });
  }

  /**
   * 添加字典条目
   */
  async addDictionaryEntry(dictionary: string, entry: any): Promise<any> {
    return this.call('add_dictionary_entry', { dictionary, entry });
  }

  /**
   * 获取统计信息
   */
  async getStats(): Promise<any> {
    return this.call('get_stats', {});
  }
}

export default PythonBridge;
