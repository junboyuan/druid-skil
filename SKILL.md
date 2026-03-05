---
name: druid-skill
description: |
  阿里巴巴 Druid 连接池集成技能。用于在 AI 辅助编码环境中配置、创建和引用 Druid 数据源。

  TRIGGER when: 用户提及 Druid、连接池、数据库连接配置、DruidDataSource、WallFilter、StatFilter、SQL 监控、数据库防火墙，或需要配置 Spring Boot 数据源监控。当用户询问数据库连接池优化、SQL 性能监控、防 SQL 注入时也应触发此技能。

  DO NOT TRIGGER when: 用户仅讨论其他连接池（HikariCP、C3P0、DBCP）而不涉及 Druid，或讨论非 Java 数据库配置。
---

# Druid Skill

阿里巴巴 Druid 数据库连接池集成技能，帮助开发者在 AI 辅助编码环境中快速配置和使用 Druid。

## 核心能力

### 1. 创建类任务

#### 1.1 创建 Spring Boot Druid 配置

当用户需要创建 Druid 数据源配置时，按以下步骤：

1. **确认依赖版本**（根据用户项目选择）
2. **生成配置文件**（application.yml 或 application.properties）
3. **生成配置类**（如需自定义配置）

**Spring Boot 配置模板：**

```yaml
# application.yml
spring:
  datasource:
    type: com.alibaba.druid.pool.DruidDataSource
    driver-class-name: com.mysql.cj.jdbc.Driver
    url: jdbc:mysql://localhost:3306/your_database?useUnicode=true&characterEncoding=utf8&useSSL=false&serverTimezone=Asia/Shanghai
    username: root
    password: your_password
    druid:
      # 连接池配置
      initial-size: 5
      min-idle: 5
      max-active: 20
      max-wait: 60000

      # 连接检测配置
      time-between-eviction-runs-millis: 60000
      min-evictable-idle-time-millis: 300000
      validation-query: SELECT 1
      test-while-idle: true
      test-on-borrow: false
      test-on-return: false

      # PSCache配置（MySQL建议关闭）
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
            multi-statement-allow: true
            none-base-statement-allow: true
```

**Maven 依赖：**

```xml
<!-- Spring Boot 2.x -->
<dependency>
    <groupId>com.alibaba</groupId>
    <artifactId>druid-spring-boot-starter</artifactId>
    <version>1.2.21</version>
</dependency>

<!-- Spring Boot 3.x -->
<dependency>
    <groupId>com.alibaba</groupId>
    <artifactId>druid-spring-boot-3-starter</artifactId>
    <version>1.2.21</version>
</dependency>
```

**Gradle 依赖：**

```groovy
// Spring Boot 2.x
implementation 'com.alibaba:druid-spring-boot-starter:1.2.21'

// Spring Boot 3.x
implementation 'com.alibaba:druid-spring-boot-3-starter:1.2.21'
```

#### 1.2 创建多数据源配置

当用户需要多数据源时，生成配置类：

```java
@Configuration
public class DruidDataSourceConfig {

    @Primary
    @Bean(name = "primaryDataSource")
    @ConfigurationProperties(prefix = "spring.datasource.primary")
    public DataSource primaryDataSource() {
        return DruidDataSourceBuilder.create().build();
    }

    @Bean(name = "secondaryDataSource")
    @ConfigurationProperties(prefix = "spring.datasource.secondary")
    public DataSource secondaryDataSource() {
        return DruidDataSourceBuilder.create().build();
    }
}
```

对应的 YAML 配置：

```yaml
spring:
  datasource:
    primary:
      type: com.alibaba.druid.pool.DruidDataSource
      driver-class-name: com.mysql.cj.jdbc.Driver
      url: jdbc:mysql://localhost:3306/primary_db
      username: root
      password: password
    secondary:
      type: com.alibaba.druid.pool.DruidDataSource
      driver-class-name: com.mysql.cj.jdbc.Driver
      url: jdbc:mysql://localhost:3306/secondary_db
      username: root
      password: password
```

#### 1.3 创建自定义 Filter

当用户需要自定义 Druid Filter（如监控、日志）：

```java
public class CustomDruidFilter extends FilterEventAdapter {

    @Override
    protected void statementExecuteBefore(StatementProxy statement, String sql) {
        // 执行前的逻辑
        long startTime = System.currentTimeMillis();
        statement.setAttribute("startTime", startTime);
    }

    @Override
    protected void statementExecuteAfter(StatementProxy statement, String sql, Throwable error) {
        // 执行后的逻辑
        Long startTime = (Long) statement.getAttribute("startTime");
        long duration = System.currentTimeMillis() - startTime;

        // 记录慢SQL
        if (duration > 1000) {
            log.warn("Slow SQL detected: {}, duration: {}ms", sql, duration);
        }
    }
}
```

### 2. 接口引用类任务

#### 2.1 DruidDataSource 核心 API

| 方法 | 用途 | 示例 |
|------|------|------|
| `getConnection()` | 获取数据库连接 | `dataSource.getConnection()` |
| `close()` | 关闭数据源 | `dataSource.close()` |
| `getActiveCount()` | 获取活跃连接数 | `dataSource.getActiveCount()` |
| `getPoolingCount()` | 获取池中空闲连接数 | `dataSource.getPoolingCount()` |
| `getWaitThreadCount()` | 获取等待获取连接的线程数 | `dataSource.getWaitThreadCount()` |
| `setInitialSize(int)` | 设置初始连接数 | `dataSource.setInitialSize(5)` |
| `setMaxActive(int)` | 设置最大活跃连接数 | `dataSource.setMaxActive(20)` |
| `setMinIdle(int)` | 设置最小空闲连接数 | `dataSource.setMinIdle(5)` |

#### 2.2 WallFilter（SQL 防火墙）配置

**目的**：防止 SQL 注入，控制 SQL 执行权限。

```java
@Bean
public WallFilter wallFilter() {
    WallFilter wallFilter = new WallFilter();
    WallConfig wallConfig = new WallConfig();

    // 允许多条SQL执行
    wallConfig.setMultiStatementAllow(true);
    // 允许非基本语句
    wallConfig.setNoneBaseStatementAllow(true);
    // 禁止删除全表
    wallConfig.setDeleteWhereNoneCheck(true);

    wallFilter.setConfig(wallConfig);
    return wallFilter;
}
```

**WallConfig 常用配置项：**

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `selectAllow` | 是否允许 SELECT | true |
| `deleteAllow` | 是否允许 DELETE | true |
| `updateAllow` | 是否允许 UPDATE | true |
| `insertAllow` | 是否允许 INSERT | true |
| `multiStatementAllow` | 是否允许多语句 | false |
| `schemaCheck` | 是否检查 schema | true |
| `tableCheck` | 是否检查表名 | true |
| `deleteWhereNoneCheck` | DELETE 必须有 WHERE | false |

#### 2.3 StatFilter（统计监控）配置

**目的**：监控 SQL 执行统计，识别性能问题。

```java
@Bean
public StatFilter statFilter() {
    StatFilter statFilter = new StatFilter();
    // 慢SQL阈值
    statFilter.setSlowSqlMillis(3000);
    // 记录慢SQL
    statFilter.setLogSlowSql(true);
    // 合并相似SQL
    statFilter.setMergeSql(true);
    return statFilter;
}
```

**监控数据获取：**

```java
// 获取 SQL 统计数据
List<JdbcSqlStat> sqlStats = DruidStatManagerFacade.getInstance().getSqlStatData(dataSource);

// 获取数据源统计
Map<String, Object> dataSourceStat = DruidStatManagerFacade.getInstance().getDataSourceStat(dataSource);
```

#### 2.4 Spring Boot Actuator 集成

```yaml
management:
  endpoints:
    web:
      exposure:
        include: health,info,druid
  endpoint:
    druid:
      enabled: true
```

#### 2.5 监控页面访问

- **内置监控页面**：`http://localhost:8080/druid/`
- **默认账号**：admin / admin（建议修改）

### 3. 最佳实践

#### 3.1 连接池参数调优

根据应用场景推荐配置：

| 场景 | initialSize | minIdle | maxActive | maxWait |
|------|-------------|---------|------------|---------|
| 小型应用 | 2 | 2 | 10 | 60000 |
| 中型应用 | 5 | 5 | 20 | 60000 |
| 大型应用 | 10 | 10 | 50 | 60000 |
| 高并发 | 10 | 10 | 100 | 30000 |

#### 3.2 安全配置建议

1. **修改监控页面密码**
2. **限制监控页面访问 IP**
3. **生产环境关闭 reset-enable**

```yaml
spring:
  datasource:
    druid:
      stat-view-servlet:
        login-username: ${DRUID_USERNAME:admin}
        login-password: ${DRUID_PASSWORD:admin}
        reset-enable: false
        allow: 127.0.0.1,192.168.1.0/24
```

#### 3.3 常见问题排查

| 问题 | 可能原因 | 解决方案 |
|------|----------|----------|
| 连接超时 | maxWait 过小或连接数不足 | 增大 maxActive 或检查连接泄漏 |
| 连接泄漏 | 未正确关闭连接 | 检查代码确保在 finally 中关闭连接 |
| 慢 SQL 多 | 索引缺失或 SQL 优化 | 查看监控页面分析 SQL |
| 内存增长 | PSCache 配置不当 | MySQL 建议关闭 PSCache |

### 4. 工作流程

当用户请求 Druid 相关配置时：

1. **分析用户需求**
   - 确认框架版本（Spring Boot 2.x / 3.x）
   - 确认数据库类型（MySQL、PostgreSQL、Oracle 等）
   - 确认是否需要多数据源

2. **生成配置**
   - 先输出 Maven/Gradle 依赖
   - 再输出 application.yml 配置
   - 如需自定义，生成 Java 配置类

3. **提供验证方法**
   - 启动应用后访问 `/druid/` 监控页面
   - 检查日志确认初始化成功
   - 使用 actuator 端点检查状态

4. **安全提醒**
   - 提醒修改默认密码
   - 建议配置 IP 白名单
   - 生产环境配置建议

## 参考资源

更多详细信息请参考 `references/` 目录：
- `api-reference.md` - 详细 API 文档
- `troubleshooting.md` - 常见问题排查

## 输出格式

创建配置时，按以下顺序输出：

1. **依赖配置**（Maven/Gradle）
2. **YAML 配置**（完整的 application.yml 片段）
3. **Java 配置类**（如需自定义）
4. **验证步骤**（如何确认配置生效）
5. **安全建议**（生产环境注意事项）