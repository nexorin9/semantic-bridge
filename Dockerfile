# Semantic Bridge - 医疗机构语义互操作中间层
# 基于 python:3.11-slim + Node.js 18

FROM python:3.11-slim

# 安装 Node.js 18
RUN apt-get update && apt-get install -y \
    curl \
    && curl -fsSL https://deb.nodesource.com/setup_18.x | bash - \
    && apt-get install -y nodejs \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# 设置工作目录
WORKDIR /app

# 复制依赖文件
COPY package*.json ./
COPY requirements.txt ./
COPY pyproject.toml ./

# 安装 Python 依赖
RUN pip install --no-cache-dir -r requirements.txt

# 安装 Node.js 依赖（包括 devDependencies 用于构建）
RUN npm install

# 复制项目源码
COPY . .

# 构建 TypeScript
RUN npm run build

# 暴露端口
EXPOSE 3000

# 启动 API 服务器
CMD ["node", "dist/api/index.js"]