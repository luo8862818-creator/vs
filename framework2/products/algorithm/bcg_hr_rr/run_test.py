#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试执行主函数

功能：
1. 执行所有 YAML 测试用例
2. 生成 Allure 报告
3. 支持命令行参数配置
4. 显示测试进度和结果统计

使用方式：
python run_test.py [options]

选项：
  -h, --help          显示帮助信息
  -v, --verbose       详细输出模式
  --report            生成 Allure 报告
  --open              生成报告后自动打开
  --clean             清理旧的测试结果
  --test-dir PATH     指定测试目录（默认：tests/test_business）
  --log-level LEVEL   设置日志级别（DEBUG/INFO/WARNING/ERROR）

示例：
  python run_test.py                    # 执行测试（不生成报告）
  python run_test.py --report           # 执行测试并生成报告
  python run_test.py --report --open    # 执行测试、生成报告并打开
"""

import os
import sys
import subprocess
import argparse
import shutil
from datetime import datetime
from typing import Optional

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


class SuiteRunner:
    """测试运行器类"""
    
    def __init__(self):
        self.test_dir = "tests/test_business"
        self.report_dir = "report"
        self.allure_results_dir = os.path.join(self.report_dir, "allure-results")
        self.allure_html_dir = os.path.join(self.report_dir, "allure-html")
        self.log_file = os.path.join("logs", "test_output.log")
        self.verbose = False
        self.log_level = "INFO"
    
    def log(self, message: str, level: str = "INFO"):
        """打印日志"""
        levels = {"DEBUG": 0, "INFO": 1, "WARNING": 2, "ERROR": 3}
        if levels.get(level, 1) >= levels.get(self.log_level, 1):
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            print(f"[{timestamp}] [{level}] {message}")
    
    def clean_old_results(self):
        """清理旧的测试结果（Allure报告）"""
        if os.path.exists(self.allure_results_dir):
            shutil.rmtree(self.allure_results_dir)
            self.log(f"已清理旧的 Allure 结果目录: {self.allure_results_dir}", "INFO")
        
        if os.path.exists(self.allure_html_dir):
            shutil.rmtree(self.allure_html_dir)
            self.log(f"已清理旧的 Allure HTML 目录: {self.allure_html_dir}", "INFO")
    
    def clean_output_dir(self):
        """清理 output 目录下的所有文件（每次测试前自动执行）"""
        output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
        if os.path.exists(output_dir):
            for filename in os.listdir(output_dir):
                file_path = os.path.join(output_dir, filename)
                try:
                    if os.path.isfile(file_path):
                        os.remove(file_path)
                        self.log(f"已清理 output 目录文件: {filename}", "DEBUG")
                except Exception as e:
                    self.log(f"清理 output 目录文件失败: {filename}, 错误: {e}", "WARNING")
            self.log(f"已清理旧的 output 目录内容", "INFO")
    
    def run_tests(self, test_path: Optional[str] = None) -> bool:
        """
        执行测试用例
        
        param: test_path 指定测试路径（可选）
        return: 测试是否全部通过
        """
        self.log("=" * 60, "INFO")
        self.log("开始执行测试用例", "INFO")
        self.log("=" * 60, "INFO")
        
        # 构建 pytest 命令
        cmd = [
            "pytest",
            test_path or self.test_dir,
            "-v",
            "--tb=short",
        ]
        
        if self.verbose:
            cmd.append("-s")
        
        self.log(f"执行命令: {' '.join(cmd)}", "DEBUG")
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
            
            # 输出测试结果
            print("\n" + "=" * 60)
            print("测试结果输出:")
            print("=" * 60)
            print(result.stdout)
            
            if result.stderr:
                print("错误输出:")
                print(result.stderr)
            
            # 将测试输出保存到 logs/test_output.log（每次运行覆盖）
            os.makedirs(os.path.dirname(self.log_file), exist_ok=True)
            with open(self.log_file, "w", encoding="utf-8") as f:
                f.write(result.stdout)
                if result.stderr:
                    f.write("\n错误输出:\n")
                    f.write(result.stderr)
            self.log(f"测试输出已保存至: {self.log_file}", "INFO")
            
            # 检查测试是否通过
            if result.returncode == 0:
                self.log("所有测试用例执行通过！", "INFO")
                return True
            else:
                self.log(f"测试失败，返回码: {result.returncode}", "ERROR")
                return False
                
        except Exception as e:
            self.log(f"测试执行失败: {str(e)}", "ERROR")
            return False
    
    def generate_allure_report(self) -> bool:
        """
        生成 Allure HTML 报告
        
        return: 是否生成成功
        """
        self.log("=" * 60, "INFO")
        self.log("开始生成 Allure 报告", "INFO")
        self.log("=" * 60, "INFO")
        
        # 确保结果目录存在
        if not os.path.exists(self.allure_results_dir):
            self.log(f"Allure 结果目录不存在: {self.allure_results_dir}", "ERROR")
            return False
        
        # 构建 allure generate 命令
        cmd = [
            "allure",
            "generate",
            self.allure_results_dir,
            "-o",
            self.allure_html_dir,
            "--clean"
        ]
        
        self.log(f"执行命令: {' '.join(cmd)}", "DEBUG")
        
        try:
            # 在 Windows 上需要使用 shell=True 来运行 allure 命令
            result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", shell=True)
            
            if result.returncode == 0:
                report_path = os.path.join(self.allure_html_dir, "index.html")
                self.log(f"Allure 报告生成成功！", "INFO")
                self.log(f"报告路径: {report_path}", "INFO")
                return True
            else:
                self.log(f"Allure 报告生成失败: {result.stderr}", "ERROR")
                return False
                
        except Exception as e:
            self.log(f"Allure 报告生成失败: {str(e)}", "ERROR")
            return False
    
    def open_report(self):
        """打开 Allure 报告（使用 allure open 命令通过 HTTP 服务器访问）"""
        report_path = os.path.join(self.allure_html_dir, "index.html")
        
        if not os.path.exists(report_path):
            self.log(f"报告文件不存在: {report_path}", "ERROR")
            return
        
        self.log(f"正在启动 Allure 报告服务器...", "INFO")
        
        try:
            # 使用 allure open 命令启动 HTTP 服务器并打开报告
            # 这是正确的方式，因为 Allure 报告是 SPA，需要通过 HTTP 访问
            cmd = ["allure", "open", self.allure_html_dir]
            subprocess.Popen(cmd, shell=True)
            self.log(f"Allure 报告服务器已启动，报告路径: {report_path}", "INFO")
            self.log(f"浏览器将自动打开报告，如果未打开请手动访问: http://localhost:5050", "INFO")
        except Exception as e:
            self.log(f"启动 Allure 报告服务器失败: {str(e)}", "ERROR")
            self.log(f"请手动打开报告文件: {report_path}", "INFO")
    
    def run(self, args):
        """
        执行完整的测试流程
        
        param: args 命令行参数
        """
        # 设置参数
        if args.verbose:
            self.verbose = True
            self.log_level = "DEBUG"
        
        if args.test_dir:
            self.test_dir = args.test_dir
        
        if args.log_level:
            self.log_level = args.log_level.upper()
        
        # 清理旧结果（Allure报告）
        if args.clean:
            self.clean_old_results()
        
        # 每次测试前自动清理 output 目录
        self.clean_output_dir()
        
        # 执行测试
        self.log(f"测试目录: {self.test_dir}", "INFO")
        tests_passed = self.run_tests()
        
        # 生成报告
        if args.report:
            report_success = self.generate_allure_report()
            
            if report_success and args.open:
                self.open_report()
        
        self.log("=" * 60, "INFO")
        self.log("测试流程结束", "INFO")
        self.log("=" * 60, "INFO")
        
        return 0 if tests_passed else 1


def main():
    """主函数入口"""
    # 解析命令行参数
    parser = argparse.ArgumentParser(
        description="测试执行主函数 - 执行 YAML 测试用例并生成 Allure 报告"
    )
    
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="详细输出模式"
    )
    
    parser.add_argument(
        "--report",
        action="store_true",
        help="生成 Allure 报告"
    )
    
    parser.add_argument(
        "--open",
        action="store_true",
        help="生成报告后自动打开"
    )
    
    parser.add_argument(
        "--clean",
        action="store_true",
        help="清理旧的测试结果"
    )
    
    parser.add_argument(
        "--force",
        action="store_true",
        help="即使测试失败也生成报告"
    )
    
    parser.add_argument(
        "--test-dir",
        type=str,
        default="tests/test_business",
        help="指定测试目录"
    )
    
    parser.add_argument(
        "--log-level",
        type=str,
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="设置日志级别"
    )
    
    args = parser.parse_args()
    
    # 创建并运行测试器
    runner = SuiteRunner()
    sys.exit(runner.run(args))


if __name__ == "__main__":
    main()
    
