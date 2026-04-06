@echo off
REM Semantic Bridge 示例运行脚本 (Windows)
REM 使用方法: scripts\run_examples.bat

echo ========================================
echo Semantic Bridge 示例运行脚本
echo ========================================
echo.

cd /d "%~dp0.."

echo [示例1] Python CLI - ICD-10编码映射
echo 命令: python scripts/cli_wrapper.py map "B20.9" --source icd10 --target his
python scripts/cli_wrapper.py map "B20.9" --source icd10 --target his
echo.

echo [示例2] Python CLI - 缩写标准化映射
echo 命令: python scripts/cli_wrapper.py map "心衰" --source hospital_custom --target nhc_standard
python scripts/cli_wrapper.py map "心衰" --source hospital_custom --target nhc_standard
echo.

echo [示例3] Python CLI - 字典列表
echo 命令: python scripts/cli_wrapper.py dict list
python scripts/cli_wrapper.py dict list
echo.

echo [示例4] Python CLI - 字典搜索
echo 命令: python scripts/cli_wrapper.py dict search "心力衰竭"
python scripts/cli_wrapper.py dict search "心力衰竭"
echo.

echo [示例5] Python CLI - 统计信息
echo 命令: python scripts/cli_wrapper.py stats
python scripts/cli_wrapper.py stats
echo.

echo [示例6] Node.js CLI - 术语映射
echo 命令: npx ts-node cli/index.ts map "B20.9" --source icd10 --target his
npx ts-node cli/index.ts map "B20.9" --source icd10 --target his
echo.

echo [示例7] Node.js CLI - 字典列表
echo 命令: npx ts-node cli/index.ts dict list
npx ts-node cli/index.ts dict list
echo.

echo [示例8] Node.js CLI - 统计信息
echo 命令: npx ts-node cli/index.ts stats
npx ts-node cli/index.ts stats
echo.

echo [示例9] 批量映射示例 (模糊匹配)
echo 命令: python scripts/cli_wrapper.py map "心梗" --source hospital_custom --target nhc_standard
python scripts/cli_wrapper.py map "心梗" --source hospital_custom --target nhc_standard
echo.

echo [示例10] 添加字典条目
echo 命令: python scripts/cli_wrapper.py dict add --system icd10 --code Z99.9 --name "依赖性医疗护理"
python scripts/cli_wrapper.py dict add --system icd10 --code Z99.9 --name "依赖性医疗护理"
echo.

echo ========================================
echo 示例运行完成
echo ========================================
