#!/usr/bin/env python3
"""
Druid 配置验证器
验证 Druid 配置是否正确
"""

import argparse
import re
from pathlib import Path
from typing import Dict, List, Tuple


def validate_yaml_config(yaml_content: str) -> List[Tuple[str, str]]:
    """验证 YAML 配置"""
    issues = []

    # 检查必要配置
    required_configs = [
        ("spring.datasource.type", "数据源类型"),
        ("spring.datasource.url", "数据库连接 URL"),
        ("spring.datasource.username", "数据库用户名"),
        ("spring.datasource.password", "数据库密码"),
        ("spring.datasource.druid.initial-size", "初始连接数"),
        ("spring.datasource.druid.max-active", "最大连接数"),
    ]

    for config, desc in required_configs:
        if config not in yaml_content:
            issues.append(("WARNING", f"缺少配置: {desc} ({config})"))

    # 检查安全配置
    if "login-password: admin" in yaml_content:
        issues.append(("SECURITY", "使用默认监控密码，建议修改"))

    if "reset-enable: false" not in yaml_content and "reset-enable: 'false'" not in yaml_content:
        issues.append(("WARNING", "建议设置 reset-enable: false 禁用重置功能"))

    # 检查连接池参数
    initial_size_match = re.search(r"initial-size:\s*(\d+)", yaml_content)
    max_active_match = re.search(r"max-active:\s*(\d+)", yaml_content)

    if initial_size_match and max_active_match:
        initial_size = int(initial_size_match.group(1))
        max_active = int(max_active_match.group(1))

        if initial_size > max_active:
            issues.append(("ERROR", f"initial-size ({initial_size}) 不能大于 max-active ({max_active})"))

        if max_active > 100:
            issues.append(("WARNING", f"max-active ({max_active}) 设置较大，请确认数据库连接数足够"))

    # 检查 Filter 配置
    if "stat:" not in yaml_content:
        issues.append(("INFO", "建议启用 StatFilter 进行 SQL 监控"))

    if "wall:" not in yaml_content:
        issues.append(("INFO", "建议启用 WallFilter 进行 SQL 防火墙保护"))

    return issues


def validate_java_config(java_content: str) -> List[Tuple[str, str]]:
    """验证 Java 配置"""
    issues = []

    # 检查必要配置
    if "@Configuration" not in java_content:
        issues.append(("ERROR", "缺少 @Configuration 注解"))

    if "DruidDataSource" not in java_content:
        issues.append(("WARNING", "建议显式使用 DruidDataSource"))

    # 检查 Servlet 注册
    if "StatViewServlet" in java_content:
        if "loginUsername" not in java_content:
            issues.append(("WARNING", "StatViewServlet 未设置登录用户名"))
        if "loginPassword" not in java_content:
            issues.append(("WARNING", "StatViewServlet 未设置登录密码"))

    # 检查 Filter 注册
    if "WebStatFilter" not in java_content:
        issues.append(("INFO", "建议配置 WebStatFilter 进行 Web 监控"))

    return issues


def validate_pom_dependency(pom_content: str) -> List[Tuple[str, str]]:
    """验证 Maven 依赖"""
    issues = []

    # 检查 Druid 依赖
    if "druid-spring-boot-starter" not in pom_content and "druid" not in pom_content:
        issues.append(("ERROR", "缺少 Druid 依赖"))

    # 检查数据库驱动
    drivers = ["mysql-connector", "postgresql", "ojdbc", "sqlserver"]
    has_driver = any(driver in pom_content for driver in drivers)
    if not has_driver:
        issues.append(("WARNING", "未检测到数据库驱动依赖"))

    return issues


def print_issues(file_type: str, issues: List[Tuple[str, str]]):
    """打印问题"""
    if not issues:
        print(f"✓ {file_type} 配置验证通过")
        return

    print(f"\n{file_type} 验证结果:")
    for level, message in issues:
        icon = {"ERROR": "✗", "WARNING": "⚠", "SECURITY": "🔒", "INFO": "ℹ"}.get(level, "•")
        print(f"  {icon} [{level}] {message}")


def main():
    parser = argparse.ArgumentParser(description="Druid 配置验证器")
    parser.add_argument("--yaml", help="YAML 配置文件路径")
    parser.add_argument("--java", help="Java 配置文件路径")
    parser.add_argument("--pom", help="pom.xml 文件路径")

    args = parser.parse_args()

    all_issues = []

    if args.yaml:
        yaml_file = Path(args.yaml)
        if yaml_file.exists():
            issues = validate_yaml_config(yaml_file.read_text())
            print_issues("YAML 配置", issues)
            all_issues.extend(issues)
        else:
            print(f"文件不存在: {yaml_file}")

    if args.java:
        java_file = Path(args.java)
        if java_file.exists():
            issues = validate_java_config(java_file.read_text())
            print_issues("Java 配置", issues)
            all_issues.extend(issues)
        else:
            print(f"文件不存在: {java_file}")

    if args.pom:
        pom_file = Path(args.pom)
        if pom_file.exists():
            issues = validate_pom_dependency(pom_file.read_text())
            print_issues("Maven 依赖", issues)
            all_issues.extend(issues)
        else:
            print(f"文件不存在: {pom_file}")

    # 统计
    error_count = sum(1 for level, _ in all_issues if level == "ERROR")
    warning_count = sum(1 for level, _ in all_issues if level in ["WARNING", "SECURITY"])

    print(f"\n总计: {error_count} 个错误, {warning_count} 个警告")

    if error_count > 0:
        return 1
    return 0


if __name__ == "__main__":
    exit(main())