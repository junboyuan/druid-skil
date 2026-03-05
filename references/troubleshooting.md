# Druid 常见问题排查指南

## 连接池问题

### 1. 连接超时/获取连接失败

**症状：**
```
com.alibaba.druid.pool.GetConnectionTimeoutException: wait millis 60000, active 20, maxActive 20
```

**排查步骤：**

1. **检查连接池配置**
```java
// 查看当前配置
DruidDataSource dataSource = (DruidDataSource) applicationContext.getBean("dataSource");
System.out.println("maxActive: " + dataSource.getMaxActive());
System.out.println("activeCount: " + dataSource.getActiveCount());
System.out.println("waitThreadCount: " + dataSource.getWaitThreadCount());
```

2. **检查连接泄漏**
```java
// 开启连接泄漏检测
dataSource.setRemoveAbandoned(true);
dataSource.setRemoveAbandonedTimeout(180); // 3分钟
dataSource.setLogAbandoned(true);  // 记录泄漏日志
```

3. **检查数据库连接数**
```sql
-- MySQL
SHOW PROCESSLIST;
SHOW STATUS LIKE 'Threads_connected';

-- 查看最大连接数
SHOW VARIABLES LIKE 'max_connections';
```

**解决方案：**
- 增大 maxActive
- 检查代码是否正确关闭连接（使用 try-with-resources）
- 增加数据库最大连接数

### 2. 连接泄漏

**症状：**
- 连接数持续增长
- 应用响应变慢
- 最终无法获取连接

**排查步骤：**

1. **开启泄漏日志**
```yaml
spring:
  datasource:
    druid:
      remove-abandoned: true
      remove-abandoned-timeout: 180
      log-abandoned: true
```

2. **检查代码**
```java
// 错误示例 - 未关闭连接
public void badExample() {
    Connection conn = dataSource.getConnection();
    Statement stmt = conn.createStatement();
    ResultSet rs = stmt.executeQuery("SELECT * FROM users");
    // 忘记关闭！
}

// 正确示例 - try-with-resources
public void goodExample() {
    try (Connection conn = dataSource.getConnection();
         Statement stmt = conn.createStatement();
         ResultSet rs = stmt.executeQuery("SELECT * FROM users")) {
        // 处理结果
    } // 自动关闭
}
```

3. **监控活跃连接**
```java
// 定时打印连接池状态
@Scheduled(fixedRate = 5000)
public void monitorDataSource() {
    DruidDataSource ds = (DruidDataSource) dataSource;
    log.info("Active: {}, Pooling: {}, Wait: {}",
        ds.getActiveCount(),
        ds.getPoolingCount(),
        ds.getWaitThreadCount());
}
```

### 3. 连接池初始化失败

**症状：**
```
java.sql.SQLException: Unable to load JDBC driver
或
java.sql.SQLException: Access denied for user
```

**排查步骤：**

1. **检查驱动类**
```xml
<!-- MySQL -->
<dependency>
    <groupId>mysql</groupId>
    <artifactId>mysql-connector-java</artifactId>
    <version>8.0.33</version>
</dependency>
```

2. **检查连接参数**
```yaml
spring:
  datasource:
    driver-class-name: com.mysql.cj.jdbc.Driver  # 注意 cj
    url: jdbc:mysql://localhost:3306/db?useSSL=false&serverTimezone=Asia/Shanghai
    username: root
    password: password
```

3. **验证连接**
```java
// 手动测试连接
@Test
public void testConnection() throws Exception {
    Class.forName("com.mysql.cj.jdbc.Driver");
    try (Connection conn = DriverManager.getConnection(url, username, password)) {
        assertTrue(conn.isValid(5));
    }
}
```

## 性能问题

### 4. 慢 SQL 问题

**症状：**
- 接口响应慢
- 数据库 CPU 高

**排查步骤：**

1. **查看监控页面**
   - 访问 `http://localhost:8080/druid/`
   - 查看 SQL 监控标签页

2. **配置慢 SQL 日志**
```yaml
spring:
  datasource:
    druid:
      filter:
        stat:
          log-slow-sql: true
          slow-sql-millis: 3000
          merge-sql: true
```

3. **分析 SQL 执行计划**
```sql
EXPLAIN SELECT * FROM users WHERE name = 'John';
```

**解决方案：**
- 添加索引
- 优化 SQL
- 开启 SQL 合并统计

### 5. 内存增长问题

**症状：**
- JVM 堆内存持续增长
- Full GC 频繁

**排查步骤：**

1. **检查 PSCache 配置**
```yaml
# MySQL 不建议开启 PSCache
spring:
  datasource:
    druid:
      pool-prepared-statements: false
      max-pool-prepared-statement-per-connection-size: -1
```

2. **使用 JProfiler/VisualVM 分析**

3. **检查 StatFilter 数据量**
```java
// 定期清理统计数据
@Scheduled(cron = "0 0 3 * * ?")  // 每天凌晨3点
public void cleanStats() {
    DruidDataSource ds = (DruidDataSource) dataSource;
    ds.getDataSourceStat().reset();
}
```

### 6. 连接池预热问题

**症状：**
- 应用启动后首次请求慢
- 冷启动性能差

**解决方案：**
```java
@Component
public class DataSourceInitializer {

    @Autowired
    private DataSource dataSource;

    @PostConstruct
    public void init() {
        DruidDataSource ds = (DruidDataSource) dataSource;
        // 预热连接池
        for (int i = 0; i < ds.getInitialSize(); i++) {
            try (Connection conn = ds.getConnection()) {
                // 执行简单查询
                try (Statement stmt = conn.createStatement();
                     ResultSet rs = stmt.executeQuery("SELECT 1")) {
                }
            } catch (Exception e) {
                log.warn("预热连接失败", e);
            }
        }
        log.info("连接池预热完成: active={}, pooling={}",
            ds.getActiveCount(), ds.getPoolingCount());
    }
}
```

## 监控问题

### 7. 监控页面无法访问

**症状：**
- 访问 /druid/ 返回 404
- 登录失败

**排查步骤：**

1. **检查配置**
```yaml
spring:
  datasource:
    druid:
      stat-view-servlet:
        enabled: true
        url-pattern: /druid/*
        login-username: admin
        login-password: admin
```

2. **检查 Spring Boot 版本**
   - Spring Boot 2.x 使用 `druid-spring-boot-starter`
   - Spring Boot 3.x 使用 `druid-spring-boot-3-starter`

3. **检查安全配置**
```java
@Configuration
public class SecurityConfig {

    @Bean
    public SecurityFilterChain filterChain(HttpSecurity http) throws Exception {
        http.authorizeHttpRequests(auth -> auth
            .requestMatchers("/druid/**").permitAll()
            // 其他配置
        );
        return http.build();
    }
}
```

### 8. 统计数据不准确

**症状：**
- SQL 统计数量不对
- 监控数据缺失

**排查步骤：**

1. **检查 Filter 配置**
```yaml
spring:
  datasource:
    druid:
      filter:
        stat:
          enabled: true
          merge-sql: true
        wall:
          enabled: true
```

2. **手动注册 Filter**
```java
@Bean
public StatFilter statFilter() {
    StatFilter filter = new StatFilter();
    filter.setMergeSql(true);
    filter.setSlowSqlMillis(3000);
    filter.setLogSlowSql(true);
    return filter;
}
```

## 安全问题

### 9. SQL 注入防护

**症状：**
- 存在 SQL 注入风险

**解决方案：**

1. **配置 WallFilter**
```yaml
spring:
  datasource:
    druid:
      filter:
        wall:
          enabled: true
          config:
            multi-statement-allow: false
            delete-where-none-check: true
            update-where-none-check: true
```

2. **自定义 WallConfig**
```java
@Bean
public WallConfig wallConfig() {
    WallConfig config = new WallConfig();
    config.setSelectAllow(true);
    config.setDeleteAllow(true);
    config.setUpdateAllow(true);
    config.setInsertAllow(true);
    config.setMultiStatementAllow(false);
    config.setDeleteWhereNoneCheck(true);
    return config;
}

@Bean
public WallFilter wallFilter(WallConfig wallConfig) {
    WallFilter filter = new WallFilter();
    filter.setConfig(wallConfig);
    return filter;
}
```

### 10. 监控页面安全

**症状：**
- 监控页面暴露风险

**解决方案：**

1. **修改默认密码**
```yaml
spring:
  datasource:
    druid:
      stat-view-servlet:
        login-username: ${DRUID_USERNAME:custom_user}
        login-password: ${DRUID_PASSWORD:strong_password_here}
```

2. **限制访问 IP**
```yaml
spring:
  datasource:
    druid:
      stat-view-servlet:
        allow: 127.0.0.1,192.168.1.0/24
        deny: 0.0.0.0/0
```

3. **禁用重置功能**
```yaml
spring:
  datasource:
    druid:
      stat-view-servlet:
        reset-enable: false
```

## 多数据源问题

### 11. 多数据源事务问题

**症状：**
- 跨数据源事务不回滚
- 事务隔离问题

**解决方案：**

1. **使用 JTA 分布式事务**
```xml
<dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-jta-atomikos</artifactId>
</dependency>
```

2. **手动管理事务**
```java
@Transactional("primaryTransactionManager")
public void primaryOperation() {
    // 主数据源操作
}

@Transactional("secondaryTransactionManager")
public void secondaryOperation() {
    // 从数据源操作
}
```

3. **避免跨数据源事务**
```java
// 拆分为多个方法，每个方法操作一个数据源
public void operation() {
    primaryService.doSomething();
    secondaryService.doSomething();
}
```

### 12. 动态数据源切换

**场景：** 需要动态切换数据源

**解决方案：**

```java
// 数据源上下文
public class DataSourceContextHolder {
    private static final ThreadLocal<String> contextHolder = new ThreadLocal<>();

    public static void setDataSource(String key) {
        contextHolder.set(key);
    }

    public static String getDataSource() {
        return contextHolder.get();
    }

    public static void clearDataSource() {
        contextHolder.remove();
    }
}

// 动态数据源
public class DynamicDataSource extends AbstractRoutingDataSource {
    @Override
    protected Object determineCurrentLookupKey() {
        return DataSourceContextHolder.getDataSource();
    }
}

// 使用
DataSourceContextHolder.setDataSource("secondary");
// 执行数据库操作
DataSourceContextHolder.clearDataSource();
```