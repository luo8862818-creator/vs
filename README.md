# 准备工作

- vscode安装sourcememo扩展插件

# 目录结构

vs/ # 一级框架
│  .gitignore # 无需纳入git仓库跟踪的文件或文件夹
│  conftest.py # 全局fixture等
│  pytest.ini # 全局pytest配置
│
├─framework2/ # 二级框架
│  └─products/
│     ├─product_type/ # 产品类型
│     │  └─product1/
│     │      ├─framework_adapter/ # 框架适配层
│     │      ├─src/ # 业务逻辑层
│     │      ├─tests/ # 测试用例
│     │      │      conftest.py # 产品内使用的fixture等
│     │      └─utils/ # 产品范围内使用的工具
│     │
│     ├─algorithm/ # 算法
│     ├─cloud/ # 云产品
│     ├─network/ # 管产品
│     └─things/ # 端产品
│
├──dist/ # 打包后的目录（包含exe文件的发布包）
│
└─utils/
        common.py # 全局通用底层工具
        sanmu.py # sanmu测试框架专用工具

# 维护说明

为使自动化测试代码仓库能持续正常运行, 暂按以下分工维护。 (后续可视情况调整)
- 个人维护: prouduct_type 以下
- 集中维护: prouduct_type 及以上 (暂由测试经理代理)

vs/
└─framework2/
    └─products/
        └─product_type/ # 产品类型

# 操作指导

[新增用例](.\readme\add_case.md)
[打包](.\readme\package.md)

[完整维护](.\readme\all.yml)
