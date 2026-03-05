#!/usr/bin/env python3
"""
Druid 配置生成器
根据用户输入生成 Druid 数据源配置文件
"""

import argparse
import json
import os
from pathlib import Path


def generate_maven_dependency(version: str, spring_boot_version: str) -> str:
    """生成 Maven 依赖"""
    artifact = (
        "druid-spring-boot-3-starter"
        if spring_boot_version.startswith("3")
        else "druid-spring-boot-starter"
    )
    return f'''<!-- Spring Boot {spring_boot_version} -->
<dependency>
    <groupId>com.alibaba</groupId>
    <artifactId>{artifact}</artifactId>
    <version>{version}</version>
</dependency>'''


def generate_gradle_dependency(version: str, spring_boot_version: str) -> str:
    """生成 Gradle 依赖"""
    artifact = (
        "druid-spring-boot-3-starter"
        if spring_boot_version.startswith("3")
        else "druid-spring-boot-starter"
    )
    return f"implementation 'com.alibaba:{artifact}:{version}'"


def generate_yaml_config(config: dict) -> str:
    """生成 YAML 配置"""
    db_type = config.get("db_type", "mysql")

    driver_map = {
        "mysql": "com.mysql.cj.jdbc.Driver",
        "postgresql": "org.postgresql.Driver",
        "oracle": "oracle.jdbc.OracleDriver",
        "sqlserver": "com.microsoft.sqlserver.jdbc.SQLServerDriver",
    }

    url_templates = {
        "mysql": "jdbc:mysql://{host}:{port}/{database}?useUnicode=true&characterEncoding=utf8&useSSL=false&serverTimezone=Asia/Shanghai",
        "postgresql": "jdbc:postgresql://{host}:{port}/{database}",
        "oracle": "jdbc:oracle:thin:@{host}:{port}:{database}",
        "sqlserver": "jdbc:sqlserver://{host}:{port};databaseName={database}",
    }

    host = config.get("host", "localhost")
    port = config.get("port", 3306 if db_type == "mysql" else 5432 if db_type == "postgresql" else 1521 if db_type == "oracle" else 1433)
    database = config.get("database", "mydb")

    url = url_templates.get(db_type, url_templates["mysql"]).format(
        host=host, port=port, database=database
    )

    initial_size = config.get("initial_size", 5)
    min_idle = config.get("min_idle", 5)
    max_active = config.get("max_active", 20)

    yaml = f'''spring:
  datasource:
    type: com.alibaba.druid.pool.DruidDataSource
    driver-class-name: {driver_map.get(db_type, driver_map["mysql"])}
    url: {url}
    username: {config.get("username", "root")}
    password: {config.get("password", "password")}
    druid:
      # 连接池配置
      initial-size: {initial_size}
      min-idle: {min_idle}
      max-active: {max_active}
      max-wait: 60000

      # 连接检测配置
      time-between-eviction-runs-millis: 60000
      min-evictable-idle-time-millis: 300000
      validation-query: SELECT 1
      test-while-idle: true
      test-on-borrow: false
      test-on-return: false

      # PSCache配置
      pool-prepared-statements: false
      max-pool-prepared-statement-per-connection-size: -1

      # 监控配置
      stat-view-servlet:
        enabled: true
        url-pattern: /druid/*
        login-username: admin
        login-password: admin
        reset-enable: false

      web-stat-filter:
        enabled: true
        url-pattern: /*
        exclusions: "*.js,*.gif,*.jpg,*.png,*.css,*.ico,/druid/*"

      filter:
        stat:
          enabled: true
          log-slow-sql: true
          slow-sql-millis: 3000
          merge-sql: true
        wall:
          enabled: true
          config:
            multi-statement-allow: true'''

    return yaml


def generate_java_config(config: dict) -> str:
    """生成 Java 配置类"""
    return '''package com.example.config;

import com.alibaba.druid.pool.DruidDataSource;
import com.alibaba.druid.support.http.StatViewServlet;
import com.alibaba.druid.support.http.WebStatFilter;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.boot.web.servlet.FilterRegistrationBean;
import org.springframework.boot.web.servlet.ServletRegistrationBean;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import javax.sql.DataSource;
import java.util.HashMap;
import java.util.Map;

@Configuration
public class DruidConfig {

    @Bean
    @ConfigurationProperties(prefix = "spring.datasource.druid")
    public DataSource dataSource() {
        return new DruidDataSource();
    }

    @Bean
    public ServletRegistrationBean<StatViewServlet> druidStatViewServlet() {
        ServletRegistrationBean<StatViewServlet> bean =
            new ServletRegistrationBean<>(new StatViewServlet(), "/druid/*");

        Map<String, String> initParams = new HashMap<>();
        initParams.put("loginUsername", "admin");
        initParams.put("loginPassword", "admin");
        initParams.put("resetEnable", "false");
        // initParams.put("allow", "127.0.0.1");

        bean.setInitParameters(initParams);
        return bean;
    }

    @Bean
    public FilterRegistrationBean<WebStatFilter> druidWebStatFilter() {
        FilterRegistrationBean<WebStatFilter> bean =
            new FilterRegistrationBean<>(new WebStatFilter());

        bean.addUrlPatterns("/*");

        Map<String, String> initParams = new HashMap<>();
        initParams.put("exclusions", "*.js,*.gif,*.jpg,*.png,*.css,*.ico,/druid/*");

        bean.setInitParameters(initParams);
        return bean;
    }
}'''


def main():
    parser = argparse.ArgumentParser(description="Druid 配置生成器")
    parser.add_argument("--output", "-o", default=".", help="输出目录")
    parser.add_argument("--db-type", default="mysql", choices=["mysql", "postgresql", "oracle", "sqlserver"])
    parser.add_argument("--host", default="localhost")
    parser.add_argument("--port", type=int)
    parser.add_argument("--database", default="mydb")
    parser.add_argument("--username", default="root")
    parser.add_argument("--password", default="password")
    parser.add_argument("--initial-size", type=int, default=5)
    parser.add_argument("--min-idle", type=int, default=5)
    parser.add_argument("--max-active", type=int, default=20)
    parser.add_argument("--spring-boot-version", default="2.7")
    parser.add_argument("--druid-version", default="1.2.21")
    parser.add_argument("--build-tool", default="maven", choices=["maven", "gradle"])
    parser.add_argument("--java-config", action="store_true", help="生成 Java 配置类")

    args = parser.parse_args()

    config = {
        "db_type": args.db_type,
        "host": args.host,
        "port": args.port,
        "database": args.database,
        "username": args.username,
        "password": args.password,
        "initial_size": args.initial_size,
        "min_idle": args.min_idle,
        "max_active": args.max_active,
    }

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    # 生成依赖
    if args.build_tool == "maven":
        dep = generate_maven_dependency(args.druid_version, args.spring_boot_version)
        dep_file = output_dir / "pom-dependency.xml"
    else:
        dep = generate_gradle_dependency(args.druid_version, args.spring_boot_version)
        dep_file = output_dir / "build-dependency.gradle"

    dep_file.write_text(dep)
    print(f"✓ 依赖配置已生成: {dep_file}")

    # 生成 YAML
    yaml = generate_yaml_config(config)
    yaml_file = output_dir / "application-druid.yml"
    yaml_file.write_text(yaml)
    print(f"✓ YAML 配置已生成: {yaml_file}")

    # 生成 Java 配置
    if args.java_config:
        java = generate_java_config(config)
        java_file = output_dir / "DruidConfig.java"
        java_file.write_text(java)
        print(f"✓ Java 配置已生成: {java_file}")

    print(f"\n配置文件已生成到: {output_dir.absolute()}")
    print("\n验证步骤:")
    print("1. 将依赖添加到 pom.xml 或 build.gradle")
    print("2. 将 YAML 配置合并到 application.yml")
    print("3. 启动应用后访问 http://localhost:8080/druid/")
    print("4. 使用 admin/admin 登录监控页面")


if __name__ == "__main__":
    main()