<div align="center">

# 🔧 APIContract-Forge

**Lightweight API Contract Testing & Documentation Sync Engine**

轻量级API契约测试与文档同步引擎

[![Python](https://img.shields.io/badge/Python-3.7+-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Zero Dependencies](https://img.shields.io/badge/Zero-Dependencies-orange.svg)]()
[![GitHub Stars](https://img.shields.io/github/stars/gitstq/APIContract-Forge?style=social)]()

[English](#english) | [简体中文](#简体中文) | [繁體中文](#繁體中文)

</div>

---

<a name="english"></a>
## 🇺🇸 English

### 🎉 Introduction

**APIContract-Forge** is a lightweight, zero-dependency Python CLI tool designed for API contract testing, OpenAPI/Swagger validation, and bidirectional code-documentation synchronization.

In modern software development, maintaining consistency between API implementations and their specifications is crucial. APIContract-Forge helps you:

- ✅ **Validate OpenAPI specifications** - Ensure your API specs follow best practices
- ✅ **Generate contract tests** - Automatically create test suites from API specs
- ✅ **Sync documentation** - Generate Markdown/HTML docs from OpenAPI specs
- ✅ **Analyze API changes** - Detect breaking changes between API versions

### ✨ Core Features

| Feature | Description |
|---------|-------------|
| 🔍 **OpenAPI Validation** | Validate OpenAPI 2.0/3.0 and Swagger specifications |
| 🧪 **Test Generation** | Generate Python, JavaScript, or curl-based contract tests |
| 📚 **Doc Generation** | Create Markdown or HTML API documentation |
| 📊 **Change Analysis** | Detect breaking changes between API versions |
| 🚀 **Zero Dependencies** | Pure Python, no external packages required |
| 🎯 **CLI Interface** | Easy-to-use command-line interface |

### 🚀 Quick Start

#### Installation

```bash
# Clone the repository
git clone https://github.com/gitstq/APIContract-Forge.git
cd APIContract-Forge

# Install (optional)
pip install .

# Or run directly
python apicontract_forge.py --help
```

#### Usage Examples

**1. Validate OpenAPI Specification**

```bash
apicontract-forge validate spec.yaml
```

**2. Generate Contract Tests**

```bash
# Generate Python tests
apicontract-forge generate-tests spec.yaml --format python --output tests/

# Generate JavaScript tests
apicontract-forge generate-tests spec.yaml --format javascript --output tests/

# Generate curl commands
apicontract-forge generate-tests spec.yaml --format curl --output tests.sh
```

**3. Generate Documentation**

```bash
# Markdown documentation
apicontract-forge generate-docs spec.yaml --format markdown --output api.md

# HTML documentation
apicontract-forge generate-docs spec.yaml --format html --output api.html
```

**4. Analyze API Changes**

```bash
apicontract-forge analyze-changes old-spec.yaml new-spec.yaml --output report.md
```

### 📖 Detailed Usage

#### Validation Output

```
🔍 Validating OpenAPI specification...
File: petstore.yaml

ℹ️  Detected OpenAPI version: 3.0.0
✓ Validation passed

📊 Specification Summary:
  Title: Pet Store API
  Version: 1.0.0
  Endpoints: 5
```

#### Generated Test Example

```python
# Auto-generated Python test
import unittest
import requests

BASE_URL = 'http://localhost:8080'

class APIContractTests(unittest.TestCase):
    def test_listPets(self):
        response = requests.get(f'{BASE_URL}/pets')
        self.assertIn(response.status_code, [200, 201, 204])
```

### 💡 Design Philosophy

APIContract-Forge was built with the following principles:

1. **Zero Dependencies** - Works out of the box without pip install nightmares
2. **Developer Experience** - Clear, colorful CLI output with helpful error messages
3. **Standards Compliant** - Full support for OpenAPI 3.0 and Swagger 2.0
4. **Extensible** - Easy to add new output formats and validators

### 📦 Packaging & Deployment

```bash
# Build distribution
make build

# Run tests
make test

# Validate example
make validate-example
```

### 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

### 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

<a name="简体中文"></a>
## 🇨🇳 简体中文

### 🎉 项目介绍

**APIContract-Forge** 是一个轻量级、零依赖的 Python CLI 工具，专为 API 契约测试、OpenAPI/Swagger 验证以及代码与文档双向同步而设计。

在现代软件开发中，维护 API 实现与其规范之间的一致性至关重要。APIContract-Forge 帮助您：

- ✅ **验证 OpenAPI 规范** - 确保您的 API 规范遵循最佳实践
- ✅ **生成契约测试** - 从 API 规范自动生成测试套件
- ✅ **同步文档** - 从 OpenAPI 规范生成 Markdown/HTML 文档
- ✅ **分析 API 变更** - 检测 API 版本之间的破坏性变更

### ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 🔍 **OpenAPI 验证** | 验证 OpenAPI 2.0/3.0 和 Swagger 规范 |
| 🧪 **测试生成** | 生成 Python、JavaScript 或基于 curl 的契约测试 |
| 📚 **文档生成** | 创建 Markdown 或 HTML API 文档 |
| 📊 **变更分析** | 检测 API 版本之间的破坏性变更 |
| 🚀 **零依赖** | 纯 Python，无需外部包 |
| 🎯 **CLI 界面** | 易于使用的命令行界面 |

### 🚀 快速开始

#### 安装

```bash
# 克隆仓库
git clone https://github.com/gitstq/APIContract-Forge.git
cd APIContract-Forge

# 安装（可选）
pip install .

# 或直接运行
python apicontract_forge.py --help
```

#### 使用示例

**1. 验证 OpenAPI 规范**

```bash
apicontract-forge validate spec.yaml
```

**2. 生成契约测试**

```bash
# 生成 Python 测试
apicontract-forge generate-tests spec.yaml --format python --output tests/

# 生成 JavaScript 测试
apicontract-forge generate-tests spec.yaml --format javascript --output tests/

# 生成 curl 命令
apicontract-forge generate-tests spec.yaml --format curl --output tests.sh
```

**3. 生成文档**

```bash
# Markdown 文档
apicontract-forge generate-docs spec.yaml --format markdown --output api.md

# HTML 文档
apicontract-forge generate-docs spec.yaml --format html --output api.html
```

**4. 分析 API 变更**

```bash
apicontract-forge analyze-changes old-spec.yaml new-spec.yaml --output report.md
```

### 📖 详细使用指南

#### 验证输出示例

```
🔍 正在验证 OpenAPI 规范...
文件: petstore.yaml

ℹ️  检测到 OpenAPI 版本: 3.0.0
✓ 验证通过

📊 规范摘要:
  标题: Pet Store API
  版本: 1.0.0
  端点: 5
```

#### 生成的测试示例

```python
# 自动生成的 Python 测试
import unittest
import requests

BASE_URL = 'http://localhost:8080'

class APIContractTests(unittest.TestCase):
    def test_listPets(self):
        response = requests.get(f'{BASE_URL}/pets')
        self.assertIn(response.status_code, [200, 201, 204])
```

### 💡 设计理念

APIContract-Forge 遵循以下设计原则：

1. **零依赖** - 开箱即用，无需 pip 安装噩梦
2. **开发者体验** - 清晰、彩色的 CLI 输出，带有有用的错误消息
3. **标准兼容** - 完全支持 OpenAPI 3.0 和 Swagger 2.0
4. **可扩展** - 易于添加新的输出格式和验证器

### 📦 打包与部署

```bash
# 构建分发包
make build

# 运行测试
make test

# 验证示例
make validate-example
```

### 🤝 贡献指南

欢迎贡献！请随时提交 Pull Request。

1. Fork 本仓库
2. 创建您的功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交您的更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 打开 Pull Request

### 📄 开源协议

本项目采用 MIT 协议 - 详情请参阅 [LICENSE](LICENSE) 文件。

---

<a name="繁體中文"></a>
## 🇹
<a name="繁體中文"></a>
## 🇹
