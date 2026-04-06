/**
 * Web API 服务器 - 语义桥接接口
 * 提供 REST 接口供前端或外部系统调用
 */

import express, { Request, Response, NextFunction } from 'express';
import cors from 'cors';
import path from 'path';
import { PythonBridge } from './python_bridge';

const app = express();
const PORT = process.env.PORT || 3000;

// 初始化 Python Bridge
const pythonBridge = new PythonBridge();

// Middleware
app.use(cors());
app.use(express.json());

// 静态文件服务 - serve web/ directory at root
// __dirname is dist/api when running compiled, so go up two levels to reach project root
const webRoot = path.resolve(__dirname, '..', '..', 'web');
app.use(express.static(webRoot));

// Health check
app.get('/api/health', (req: Request, res: Response) => {
  res.json({ status: 'ok', timestamp: new Date().toISOString() });
});

// POST /api/map - 术语映射
app.post('/api/map', async (req: Request, res: Response, next: NextFunction) => {
  try {
    const { term, source, target } = req.body;

    if (!term || !source || !target) {
      res.status(400).json({
        success: false,
        error: '缺少必要参数: term, source, target'
      });
      return;
    }

    const result = await pythonBridge.mapTerm(term, source, target);
    res.json(result);
  } catch (error: any) {
    next(error);
  }
});

// GET /api/dict/systems - 支持的系统列表
app.get('/api/dict/systems', async (req: Request, res: Response, next: NextFunction) => {
  try {
    const result = await pythonBridge.getSupportedSystems();
    res.json(result);
  } catch (error: any) {
    next(error);
  }
});

// GET /api/dict/search - 搜索术语
app.get('/api/dict/search', async (req: Request, res: Response, next: NextFunction) => {
  try {
    const { query, system } = req.query;

    if (!query || typeof query !== 'string') {
      res.status(400).json({
        success: false,
        error: '缺少必要参数: query'
      });
      return;
    }

    const result = await pythonBridge.searchDictionary(query);
    res.json(result);
  } catch (error: any) {
    next(error);
  }
});

// POST /api/dict/add - 添加术语到字典
app.post('/api/dict/add', async (req: Request, res: Response, next: NextFunction) => {
  try {
    const { dictionary, entry } = req.body;

    if (!dictionary || !entry) {
      res.status(400).json({
        success: false,
        error: '缺少必要参数: dictionary, entry'
      });
      return;
    }

    const result = await pythonBridge.addDictionaryEntry(dictionary, entry);
    res.json(result);
  } catch (error: any) {
    next(error);
  }
});

// GET /api/stats - 映射统计
app.get('/api/stats', async (req: Request, res: Response, next: NextFunction) => {
  try {
    const result = await pythonBridge.getStats();
    res.json(result);
  } catch (error: any) {
    next(error);
  }
});

// SPA fallback - 所有未匹配的路由返回 index.html
// Express 5 使用 regex 替代 * 通配符
app.get(/^\/(?!api).*/, (req: Request, res: Response) => {
  res.sendFile(path.join(webRoot, 'index.html'));
});

// Error handling middleware
app.use((err: Error, req: Request, res: Response, next: NextFunction) => {
  console.error('API Error:', err.message);
  res.status(500).json({
    success: false,
    error: err.message || 'Internal server error'
  });
});

// Start server
if (require.main === module) {
  app.listen(PORT, () => {
    console.log(`语义桥接 API 服务器已启动: http://localhost:${PORT}`);
    console.log(`Web 界面: http://localhost:${PORT}/`);
    console.log(`健康检查: http://localhost:${PORT}/api/health`);
    console.log(`术语映射: POST http://localhost:${PORT}/api/map`);
    console.log(`系统列表: GET http://localhost:${PORT}/api/dict/systems`);
    console.log(`搜索术语: GET http://localhost:${PORT}/api/dict/search?query=<term>`);
    console.log(`添加术语: POST http://localhost:${PORT}/api/dict/add`);
    console.log(`映射统计: GET http://localhost:${PORT}/api/stats`);
  });
}

export default app;
